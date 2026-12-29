
def _normalize_staff_workbook(wb):
    import math
    import re

    tol_re = re.compile(
        r"(отклонени[ея]|плоскостност|вертикальност|высота типового|"
        r"этажного здания|выполнить с шагом|min\s*[≥>=])",
        re.I,
    )
    fastener_re = re.compile(r"(анкер|ejot|дюбел|болт|гайк|саморез|шуруп|шайб)", re.I)
    unit_norms = {
        "шт.": 120.0,
        "шт": 120.0,
        "м": 45.0,
        "п.м.": 45.0,
        "м2": 30.0,
        "м²": 30.0,
        "м3": 12.0,
        "м³": 12.0,
        "кг": 180.0,
        "т": 1.5,
    }

    def _to_float(val) -> float:
        if isinstance(val, (int, float)):
            return float(val)
        s = str(val or "").replace("\xa0", "").replace(" ", "").replace(",", ".")
        try:
            return float(s)
        except ValueError:
            return 0.0

    def _pick_transport(qty: float, unit: str) -> str:
        u = unit.lower().strip()
        tons = qty if u in ("т", "t") else (qty / 1000.0 if u == "кг" else 0.0)
        if tons > 20:
            trips = math.ceil(tons / 20.0)
            return f"Поэтапная поставка: {trips} рейс(ов) × 20 т (шаланда / фура)"
        if tons > 5:
            return "Бортовая фура 20 т / длинномер (гидроманипулятор)"
        if tons > 1.5:
            return "Среднетоннажный грузовик 5 т (манипулятор)"
        return "Малотоннажный фургон до 1.5 т / сборный груз"

    ws_buy = wb["1. Снабжение (Закупки)"] if "1. Снабжение (Закупки)" in wb.sheetnames else None
    ws_pto = wb["2. ПТО и BIM-сверка"] if "2. ПТО и BIM-сверка" in wb.sheetnames else None
    ws_log = wb["3. Логистика и ГПР"] if "3. Логистика и ГПР" in wb.sheetnames else None
    if not ws_buy:
        return
    from storage_control.services.floor_sanity_engine import evaluate_object_items

    clean_items = []
    pto_items = []
    for r in range(2, ws_buy.max_row + 1):
        vals = [ws_buy.cell(row=r, column=c).value for c in range(1, ws_buy.max_column + 1)]
        joined = " ".join(str(v or "") for v in vals)
        if "ИТОГО ПО ВЕДОМОСТИ" in joined.upper() or not any(vals):
            continue
        mark = str(vals[1] or "По плану РД") if len(vals) > 1 else "По плану РД"
        grp = str(vals[2] or "") if len(vals) > 2 else ""
        name = str(vals[3] or "").strip() if len(vals) > 3 else ""
        unit = str(vals[4] or "шт.").strip() if len(vals) > 4 else "шт."
        qty = _to_float(vals[5]) if len(vals) > 5 else 0.0
        stock = _to_float(vals[6]) if len(vals) > 6 else 0.0
        if not name:
            continue
        if tol_re.search(name):
            pto_items.append((name, mark, f"{qty:g} {unit}"))
            continue
        if unit.upper() in ("Т", "T") and fastener_re.search(name):
            unit = "шт."
        clean_items.append((mark, grp, name, unit, qty, stock))

    if ws_buy.max_row > 1:
        ws_buy.delete_rows(2, ws_buy.max_row - 1)
    totals_by_unit = {}
    floors = 1
    for p_name, _pm, p_val in pto_items:
        mf = re.search(r"(\d+)\s*-?\s*ти\s*этаж", f"{p_name} {p_val}", re.I)
        if mf:
            floors = max(floors, int(mf.group(1)))
    facade_item_re = re.compile(r"(анкер|ejot|дюбел|болт|гайк|саморез|шуруп|шайб|заклёп|заклеп|кронштейн|профил|утеплит|мембран|кляймер|облицов)", re.I)
    for idx, (mark, grp, name, unit, qty, stock) in enumerate(clean_items, start=1):
        deficit = max(0.0, round(qty - stock, 2))
        note = "По кратности упаковки"
        if floors > 1 and facade_item_re.search(name):
            per_floor = round(qty / floors, 2)
            with_reserve = round(qty * 1.08, 2)
            note = f"1–{floors} эт.: ~{per_floor:g} {unit}/эт. · с запасом +8%: {with_reserve:g} {unit}"
            if fastener_re.search(name) and unit in ("шт.", "шт") and qty < floors * 150:
                note = f"ПРОВЕРИТЬ! Мало на {floors} эт. ({per_floor:g}/эт.); ориентир от {floors * 150} шт."
                if ws_pto:
                    pto_items.append((name, f"1–{floors} эт.", f"заявлено {qty:g} шт. (< {floors * 150} шт. на {floors} эт.)"))
        totals_by_unit[unit] = round(totals_by_unit.get(unit, 0.0) + deficit, 2)
        ws_buy.append([idx, mark, grp, name, unit, qty, stock, deficit, note])
    summary = " | ".join(f"{u}: {v:g}" for u, v in totals_by_unit.items()) or "0"
    ws_buy.append(["", "", "ИТОГО ПО ВЕДОМОСТИ", f"Чистых ТМЦ: {len(clean_items)} (по ед. изм.)", "—", summary, "", "", ""])

    if ws_pto:
        if ws_pto.max_row > 1:
            ws_pto.delete_rows(2, ws_pto.max_row - 1)
        for idx, (name, mark, param_val) in enumerate(pto_items, start=1):
            ws_pto.append([
                idx,
                f"PTO-TOL-{idx:02d}",
                "АР / КМ / НВФ",
                mark,
                "На проверку ПТО",
                f"Контрольный параметр / допуск ({param_val}): {name}",
                "Инженер ПТО",
            ])

    if ws_log:
        if ws_log.max_row > 1:
            ws_log.delete_rows(2, ws_log.max_row - 1)
        for idx, (_mark, _grp, name, unit, qty, stock) in enumerate(clean_items, start=1):
            deficit = max(0.0, round(qty - stock, 2))
            norm = unit_norms.get(unit.lower(), 25.0)
            shifts = max(1, math.ceil(deficit / norm)) if deficit > 0 else 0
            ws_log.append([
                idx,
                name,
                deficit,
                unit,
                _pick_transport(deficit, unit),
                f"{shifts} см. (по 8 ч) · звено 2 чел. (норма {norm:g} {unit}/см.)",
            ])

# -*- coding: utf-8 -*-
import io
from decimal import Decimal
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from storage_control.models import PurchaseRequest, BimCrossLink
from storage_control.services.route_tracer import build_engineering_procurement_rows

HEADER_FILL = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
HEADER_FONT = Font(name="Calibri", size=11, bold=True, color="FFD700")
TOTAL_FILL = PatternFill(start_color="E2E8F0", end_color="E2E8F0", fill_type="solid")
TOTAL_FONT = Font(name="Calibri", size=11, bold=True, color="0F172A")
LINK_FONT = Font(name="Calibri", size=10, underline="single", color="0284C7")
THIN_BORDER = Border(
    left=Side(style="thin", color="CBD5E1"),
    right=Side(style="thin", color="CBD5E1"),
    top=Side(style="thin", color="CBD5E1"),
    bottom=Side(style="thin", color="CBD5E1"),
)


def _style_header(ws, headers, widths):
    ws.append(list(headers))
    for col_idx, width in enumerate(widths, start=1):
        cell = ws.cell(row=1, column=col_idx)
        cell.fill = HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = THIN_BORDER
        col_letter = openpyxl.utils.get_column_letter(col_idx)
        ws.column_dimensions[col_letter].width = width
    ws.row_dimensions.height = 28
    ws.freeze_panes = "A2"


def build_staff_excel_bytes(doc=None) -> bytes:
    """Формирует очищенный штабной Excel (.xlsx) из 3 листов с инженерной группировкой."""
    wb = openpyxl.Workbook()

    qs = PurchaseRequest.objects.select_related("document").order_by("discipline", "room_info", "id")
    if doc is not None:
        qs = qs.filter(document=doc)
    raw_items = list(qs)
    clean_rows = build_engineering_procurement_rows(raw_items)

    # --- ЛИСТ 1: СНАБЖЕНИЕ (ОЧИЩЕННАЯ СВОДНАЯ ВЕДОМОСТЬ) ---
    ws_buy = wb.active
    ws_buy.title = "1. Снабжение (Закупки)"
    buy_headers = (
        "№", "Помещение / Отметка", "Группа снабжения", "Чистое наименование ТМЦ",
        "Ед. изм.", "По проекту", "На складе", "К закупке (Дефицит)",
        "Кратность поставки", "Срок и звено (ЕНиР)", "BIM / Поставщик", "Ответственный"
    )
    buy_widths = (5, 20, 26, 40, 10, 14, 13, 16, 26, 28, 32, 18)
    _style_header(ws_buy, buy_headers, buy_widths)

    buy_rows = [r for r in clean_rows if r["record_type"] == "BUY"]
    total_req = Decimal("0")
    total_def = Decimal("0")

    for idx, r in enumerate(buy_rows, start=1):
        req_v = Decimal(str(r["required_qty"]))
        stk_v = Decimal(str(r["stock_qty"]))
        def_v = Decimal(str(r["deficit_qty"]))
        total_req += req_v
        total_def += def_v
        bim_or_vendor = r["bim_badge"] or r["vendor_badge"] or "По проекту РД"

        ws_buy.append([
            idx,
            r["location"],
            r["node_cabinet"],
            r["material_name"],
            r["unit"],
            float(req_v),
            float(stk_v),
            float(def_v),
            r["pack_hint"] or "Стандартная поставка",
            r["schedule_hint"],
            bim_or_vendor,
            r["assigned_itr"],
        ])
        r_num = ws_buy.max_row
        for c in range(1, 13):
            cell = ws_buy.cell(row=r_num, column=c)
            cell.border = THIN_BORDER
            cell.alignment = Alignment(vertical="center", wrap_text=True)

    # Итоговая строка внизу Листа 1
    ws_buy.append([
        "", "", "ИТОГО ПО ВЕДОМОСТИ:", f"Всего чистых позиций: {len(buy_rows)}",
        "—", float(total_req), 0.0, float(total_def), "", "", "", ""
    ])
    tot_row = ws_buy.max_row
    for c in range(1, 13):
        c_obj = ws_buy.cell(row=tot_row, column=c)
        c_obj.fill = TOTAL_FILL
        c_obj.font = TOTAL_FONT
        c_obj.border = THIN_BORDER

    # --- ЛИСТ 2: ПТО, BIM-КОЛЛИЗИИ И ДОПУСКИ ---
    ws_pto = wb.create_sheet(title="2. ПТО и BIM-сверка")
    pto_headers = (
        "№", "Сквозной BIM-тег / Узел", "Разделы РД", "Оси и отметка",
        "Статус сверки", "Инженерный вывод и рекомендации ПТО", "Ответственный"
    )
    pto_widths = (5, 32, 16, 24, 24, 48, 20)
    _style_header(ws_pto, pto_headers, pto_widths)

    bim_links = list(BimCrossLink.objects.all())
    for idx, bl in enumerate(bim_links, start=1):
        ws_pto.append([
            idx,
            bl.bim_tag,
            f"{bl.source_discipline} ↔ {bl.target_discipline}",
            bl.axes_and_elevation or "По плану",
            bl.get_link_status_display(),
            bl.engineering_note,
            bl.assigned_to,
        ])
        r_num = ws_pto.max_row
        for c in range(1, 8):
            ws_pto.cell(row=r_num, column=c).border = THIN_BORDER
            ws_pto.cell(row=r_num, column=c).alignment = Alignment(vertical="center", wrap_text=True)

    # --- ЛИСТ 3: ЛОГИСТИКА И ОБЪЁМЫ ГПР ---
    ws_log = wb.create_sheet(title="3. Логистика и ГПР")
    log_headers = (
        "№", "Наименование позиции", "Объём", "Ед. изм.",
        "Расчёт логистики и транспорта", "График производства работ (ГПР)"
    )
    log_widths = (5, 38, 14, 10, 42, 38)
    _style_header(ws_log, log_headers, log_widths)

    for idx, r in enumerate(buy_rows, start=1):
        low = r["material_name"].lower()
        if any(w in low for w in ("труб", "пнд", "пэ ", "уголок", "полоса")):
            tr_hint = "Длинномер / бортовой а/м 6 м (погрузка краном/манипулятором)"
        elif "бордюр" in low or "блок" in low or "пазогребнев" in low:
            tr_hint = "Манипулятор / шаланда на поддонах (пакетирование стяжной лентой)"
        elif "кабел" in low:
            tr_hint = "Барабаны на кран-борте с фиксацией клиньями (запрет сбрасывания)"
        else:
            tr_hint = "Сборный груз / малотоннажный фургон (ТК Деловые Линии / ПЭК)"

        ws_log.append([
            idx,
            r["material_name"],
            float(r["required_qty"]),
            r["unit"],
            tr_hint,
            r["schedule_hint"],
        ])
        r_num = ws_log.max_row
        for c in range(1, 7):
            ws_log.cell(row=r_num, column=c).border = THIN_BORDER
            ws_log.cell(row=r_num, column=c).alignment = Alignment(vertical="center", wrap_text=True)

    buf = io.BytesIO()
    _normalize_staff_workbook(wb)
    wb.save(buf)
    return buf.getvalue()
