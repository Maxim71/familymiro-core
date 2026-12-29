# -*- coding: utf-8 -*-
import io
import re
from datetime import date, timedelta
from decimal import Decimal
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from storage_control.models import Document, PurchaseRequest
from storage_control.services.smart_router import is_noise_for_document

HEADER_FILL = PatternFill(start_color="0F172A", end_color="0F172A", fill_type="solid")
HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="38BDF8")
MILESTONE_FILL = PatternFill(start_color="E0F2FE", end_color="E0F2FE", fill_type="solid")
THIN_BORDER = Border(
    left=Side(style="thin", color="CBD5E1"),
    right=Side(style="thin", color="CBD5E1"),
    top=Side(style="thin", color="CBD5E1"),
    bottom=Side(style="thin", color="CBD5E1"),
)

DISCIPLINE_RULES = {
    "ГП":   (10, "Подготовка территории, геодезия и вертикальная планировка", Decimal("500"), "Старт работ на площадке"),
    "КЖ":   (20, "Земляные работы и монолитный железобетон", Decimal("350"), "После разбивки осей и шурфления"),
    "КМ":   (30, "Монтаж несущих металлоконструкций", Decimal("15"), "После набора прочности фундаментов"),
    "ННС":  (35, "Наружные инженерные сети и колодцы", Decimal("120"), "До обратной засыпки и благоустройства"),
    "ЗКВС": (36, "Наружные сети водоснабжения и канализации", Decimal("120"), "До устройства дорожной одежды"),
    "АР":   (40, "Архитектурно-строительные работы, кровля и фасад", Decimal("180"), "После закрытия несущего каркаса"),
    "ОВ":   (50, "Отопление, вентиляция и кондиционирование", Decimal("90"), "После устройства перегородок и проёмов"),
    "ВК":   (52, "Внутренний водопровод и канализация", Decimal("80"), "Параллельно с общестроительными работами"),
    "ЭС":   (55, "Электроснабжение и силовое оборудование", Decimal("150"), "После оштукатуривания и закрытия контура"),
    "СПА":  (58, "Пожарная автоматика, сигнализация и оповещение (СПА/АПС)", Decimal("30"), "После монтажа кабельных трасс"),
    "СКС":  (60, "Структурированные кабельные системы и АСУ ТП", Decimal("25"), "После чистовой отделки серверных и пом."),
    "АИ":   (70, "Архитектурные интерьеры и чистовая отделка", Decimal("120"), "После завершения скрытых инженерных трасс"),
}


def _extract_book_sort_key(doc_title: str) -> tuple:
    upper = (doc_title or "").upper()
    disc_order = 90
    for code, rule in DISCIPLINE_RULES.items():
        if code in upper:
            disc_order = rule[0]
            break

    m_num = re.search(r'(?:КЖ|АР|АСКС|СПА|ОВ|ВК|ЭС|ГП|ННС|КМ)\s*0*(\d+(?:[\.,]\d+)?)', upper)
    book_num = float(m_num.group(1).replace(',', '.')) if m_num else 999.0
    return (disc_order, book_num, doc_title)


def _add_work_days(start_dt: date, days: int) -> date:
    cur = start_dt
    added = 0
    while added < max(1, days):
        cur += timedelta(days=1)
        if cur.weekday() < 5:
            added += 1
    return cur


def _is_valid_gpr_item(doc_title: str, item: PurchaseRequest) -> bool:
    raw = (item.material_name or "").strip()
    low = raw.lower()
    if len(raw) < 6 or re.search(r'[\u4e00-\u9fff]', raw):
        return False
    if is_noise_for_document(doc_title, raw):
        return False
    if re.match(r'^(?:наименование|площадь|итого|всего|типотделки|объем|объём)\b', low):
        return False
    return True


def _clean_gpr_qty(item: PurchaseRequest) -> Decimal:
    qty = item.required_qty or Decimal("1")
    u = (item.unit or "").strip().lower()
    # Отсекаем 5-9 значные заводские артикулы (9368002, 425533, 250003) в штучных позициях
    if u in ("шт", "шт.", "компл", "компл.") and qty >= Decimal("2500"):
        return Decimal("1")
    return qty


def build_customer_gpr_excel(doc_id=None, start_date: date = None) -> bytes:
    """
    Контур №2: Генерирует чистый Календарный график производства работ (ГПР) для Заказчика (.xlsx)
    без дублей томов, без мусорных шапок и без искажения сроков из-за заводских артикулов.
    """
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Календарный график (ГПР)"

    headers = (
        "№ п/п", "Раздел РД", "Том-основание", "Наименование этапа / комплекса работ",
        "Физический объём", "Ед. изм.", "Расчётная длительность (смен)",
        "Плановый старт", "Плановый финиш", "Технологическая связь и аргументация"
    )
    widths = (7, 12, 24, 38, 16, 10, 16, 14, 14, 42)

    ws.append(list(headers))
    for idx, w in enumerate(widths, start=1):
        c = ws.cell(row=1, column=idx)
        c.fill = HEADER_FILL
        c.font = HEADER_FONT
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = THIN_BORDER
        ws.column_dimensions[openpyxl.utils.get_column_letter(idx)].width = w
    ws.row_dimensions.height = 30
    ws.freeze_panes = "A2"

    docs_qs = Document.objects.exclude(work_status="ARCHIVED").order_by("-revision_num", "-id")
    if doc_id:
        docs_qs = docs_qs.filter(id=doc_id)

    # Оставляем по одному актуальному экземпляру каждого тома (убираем дубли повторных загрузок)
    unique_docs = {}
    for d in docs_qs:
        if d.title not in unique_docs:
            unique_docs[d.title] = d

    sorted_docs = sorted(unique_docs.values(), key=lambda d: _extract_book_sort_key(d.title))
    cursor_date = start_date or date.today()
    step_num = 0

    for doc in sorted_docs:
        raw_reqs = list(PurchaseRequest.objects.filter(document=doc))
        reqs = [r for r in raw_reqs if _is_valid_gpr_item(doc.title, r)]
        if not reqs:
            continue

        disc = reqs[0].discipline or "РД"
        if "СПА" in doc.title.upper():
            disc = "СПА"
        _, default_stage_name, norm_per_shift, tech_link = DISCIPLINE_RULES.get(
            disc, (90, f"Комплекс работ по разделу {disc}", Decimal("50"), "Согласно проекту РД")
        )

        tep_list = [r for r in reqs if r.record_type == "TEP"]
        buy_list = [r for r in reqs if r.record_type == "BUY"]

        if tep_list:
            for item in tep_list:
                step_num += 1
                qty = _clean_gpr_qty(item)
                if "ручн" in item.material_name.lower() or "добор" in item.material_name.lower():
                    rate = Decimal("35")
                elif "выемк" in item.material_name.lower() or "котлован" in item.material_name.lower():
                    rate = Decimal("450")
                else:
                    rate = norm_per_shift

                shifts = max(1, min(90, int((qty / rate).to_integral_value())))
                end_dt = _add_work_days(cursor_date, shifts)
                pred_txt = f"После этапа №{step_num - 1}; {tech_link}" if step_num > 1 else tech_link

                ws.append([
                    step_num, disc, doc.title, item.material_name,
                    float(qty), item.unit, shifts,
                    cursor_date.strftime("%d.%m.%Y"), end_dt.strftime("%d.%m.%Y"),
                    pred_txt
                ])
                r_num = ws.max_row
                for col in range(1, 11):
                    ws.cell(row=r_num, column=col).border = THIN_BORDER
                    ws.cell(row=r_num, column=col).alignment = Alignment(vertical="center", wrap_text=True)
                cursor_date = end_dt

    RF_FIXED_HOLIDAYS = {
        (1, 1), (1, 2), (1, 3), (1, 4), (1, 5), (1, 6), (1, 7), (1, 8),
        (2, 23), (3, 8), (5, 1), (5, 9), (6, 12), (11, 4),
    }

    def _is_rf_workday(dt) -> bool:
        return dt.weekday() < 5 and (dt.month, dt.day) not in RF_FIXED_HOLIDAYS

    def _add_work_days(start_dt, work_days: int):
        from datetime import timedelta as _step_td
        cur = start_dt
        while not _is_rf_workday(cur):
            cur += _step_td(days=1)
        left = max(1, int(work_days)) - 1
        while left > 0:
            cur += _step_td(days=1)
            if _is_rf_workday(cur):
                left -= 1
        return cur

    if buy_list:
        from datetime import timedelta as _td

        from storage_control.services.floor_sanity_engine import evaluate_object_items
        ev_gpr = evaluate_object_items([
            {
                "name": str(getattr(b, "material_name", "") or getattr(b, "name", "") or ""),
                "unit": str(getattr(b, "unit", "") or "шт."),
                "qty": float(_clean_gpr_qty(b)),
            }
            for b in buy_list
        ])
        by_unit: dict[str, list[Decimal]] = {}
        for row_b in ev_gpr["buy_items"]:
            u = row_b["unit"]
            by_unit.setdefault(u, []).append(Decimal(str(row_b["qty"])))

        unit_groups = []
        for u, qtys in sorted(by_unit.items(), key=lambda kv: (-len(kv[1]), kv[0])):
            net_u = sum(qtys, Decimal("0"))
            gross_u = (net_u * Decimal("1.08")).quantize(Decimal("0.01"))
            real_norm = min(norm_per_shift, Decimal("35"))
            sh_u = max(1, int(((gross_u / real_norm) + Decimal("0.999")).to_integral_value()))
            unit_groups.append((u, len(items), net_u, gross_u, sh_u, real_norm))

        total_mount_shifts = sum(g[4] for g in unit_groups)
        total_net = sum((g[2] for g in unit_groups), Decimal("0"))
        primary_unit = unit_groups[0][0]
        title_low = f"{doc.title} {default_stage_name}".lower()
        is_apartment = any(k in title_low for k in ("квартир", "комнат", "ремонт", "санузел", "кухн", "интерьер"))
        is_winter = (not is_apartment) and cursor_date.month in (11, 12, 1, 2, 3)
        weather_shifts = max(1, int((Decimal(total_mount_shifts) * Decimal("0.20")).to_integral_value())) if is_winter else 0

        stages = [
            ("Входной контроль ЖВК, доставка и подъём", total_net, primary_unit, max(1, (total_mount_shifts + 9) // 10), "Сверка паспортов/УПД и разгрузка до монтажа"),
            ("Защита пола, дверей и подъезда (стремянки/подмости)" if is_apartment else "Монтаж лесов / подмостей и ограждение зоны", total_net, primary_unit, 1 if is_apartment else max(2, total_mount_shifts // 6), "Внутренний контур квартиры" if is_apartment else "Безопасный фронт работ (СП 48.13330)"),
        ]
        for u, cnt_u, net_u, gross_u, sh_u, r_norm in unit_groups:
            stages.append((
                f"{default_stage_name} — группа [{u}] ({cnt_u} поз., нетто {net_u:g} -> брутто {gross_u:g} {u})",
                gross_u,
                u,
                sh_u,
                f"Подрезка +8%; норма {r_norm:g} {u}/см.; {tech_link}",
            ))
        stages.append(("Технологическая пауза (сушка / набор прочности)", Decimal("1"), "сут.", 1, "Не сокращается числом людей"))
        if weather_shifts:
            stages.append(("Зимний погодный резерв (+20% смен)", Decimal(weather_shifts), "смен", weather_shifts, "Ветер/осадки/мороз (Москва/МО); ст. 112 ТК РФ"))
        stages.append(("Уборка квартиры и сдача по Акту приёмки" if is_apartment else "Демонтаж лесов, уборка и сдача по АОСР", total_net, primary_unit, 1 if is_apartment else max(1, total_mount_shifts // 8), "После приёмки всех групп без наложений"))

        planned_rows = []
        for st_title, st_qty, st_unit, st_shifts, st_note in stages:
            step_num += 1
            st_start = cursor_date
            while not _is_rf_workday(st_start):
                st_start += _td(days=1)
            end_dt = _add_work_days(st_start, st_shifts)
            pred_txt = f"После этапа {step_num - 1}; {st_note}" if step_num > 1 else st_note
            planned_rows.append((step_num, st_title, st_qty, st_unit, st_shifts, st_start, end_dt, pred_txt))
            cursor_date = end_dt + _td(days=1)

        if planned_rows:
            cal_start = planned_rows[0][5]
            cal_end = planned_rows[-1][6]
            cal_days = []
            d_cur = cal_start
            while d_cur <= cal_end and len(cal_days) < 120:
                cal_days.append(d_cur)
                d_cur += _td(days=1)
            hdr_row = max(1, ws.max_row)
            for idx_d, d_val in enumerate(cal_days, start=11):
                wk = ((d_val - cal_start).days // 7) + 1
                tag = "ПР" if not _is_rf_workday(d_val) else d_val.strftime("%d.%m")
                cell = ws.cell(row=hdr_row, column=idx_d, value=f"Н{wk}\n{tag}")
                cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
                from openpyxl.utils import get_column_letter
                ws.column_dimensions[get_column_letter(idx_d)].width = 6.2

            for s_num, st_title, st_qty, st_unit, st_shifts, st_start, end_dt, pred_txt in planned_rows:
                ws.append([
                    s_num,
                    disc,
                    doc.title,
                    st_title,
                    float(st_qty),
                    st_unit,
                    st_shifts,
                    st_start.strftime("%d.%m.%Y"),
                    end_dt.strftime("%d.%m.%Y"),
                    pred_txt,
                ])
                r_num = ws.max_row
                for col in range(1, 11):
                    ws.cell(row=r_num, column=col).border = THIN_BORDER
                    ws.cell(row=r_num, column=col).alignment = Alignment(vertical="center", wrap_text=True)
                for idx_d, d_val in enumerate(cal_days, start=11):
                    mark = "■" if (st_start <= d_val <= end_dt and _is_rf_workday(d_val)) else ("·" if not _is_rf_workday(d_val) else "")
                    c_day = ws.cell(row=r_num, column=idx_d, value=mark)
                    c_day.border = THIN_BORDER
                    c_day.alignment = Alignment(horizontal="center", vertical="center")

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()
