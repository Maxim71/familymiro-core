
def scan_client_pdf_for_paint(cid: int, obj_name: str = "") -> list[tuple[str, float, str]]:
    from pathlib import Path as _P
    intake_dir = _P("media/intake")
    if not intake_dir.is_dir():
        return []
    pdfs = sorted(intake_dir.glob("*.pdf"), key=lambda p: p.stat().st_mtime, reverse=True)
    target = None
    for p in pdfs:
        if "ар1" in p.name.lower() or "ap1" in p.name.lower() or f"_{cid}_" in p.name:
            target = p
            break
    if target is None and pdfs:
        target = pdfs[0]
    if target is None:
        return []

    found: list[tuple[str, float, str]] = []
    seen: set[str] = set()
    try:
        from pypdf import PdfReader
        reader = PdfReader(str(target))
        for page in reader.pages:
            txt = page.extract_text() or ""
            for raw_ln in txt.splitlines():
                ln = re.sub(r"\s+", " ", raw_ln).strip()
                if not is_clean_work_line(ln):
                    continue
                is_lkm = (
                    _matches_any(ln, SYNONYMS["paint"])
                    or _matches_any(ln, SYNONYMS["primer"])
                    or _matches_any(ln, SYNONYMS["putty"])
                    or bool(RAL_RE.search(ln))
                )
                if not is_lkm:
                    continue
                key = re.sub(r'^[\d.()\-\s]+', '', ln.lower())[:72]
                if key in seen:
                    continue
                seen.add(key)
                ma = AREA_RE.search(ln)
                qty = float(ma.group(1).replace(",", ".")) if ma else 1.0
                un = "м²" if ma else "поз."
                found.append((ln[:140], qty, un))
                if len(found) >= 40:
                    return found
    except Exception:
        pass
    return found

import html
import re

SYNONYMS = {
    "paint": (
        "краск", "покрас", "окрас", "окраш", "эмал", "водоэмульс", "вд-ак",
        "акрил", "латекс", "силикон", "силикат", "алкид", "фасадн",
        "интерьерн", "моюще", "огнезащит", "tikkurila", "dulux", "caparol",
        "ceresit", "marshall", "parade", "alpina", "ral", "ncs", "колер",
    ),
    "primer": ("грунт", "праймер", "бетоноконтакт", "ct 17", "ст 17", "глубок"),
    "putty": ("шпакл", "шпатл", "финишн", "выравниван", "ветонит", "vetonit", "sheetrock"),
    "color_words": (
        "белый", "белая", "белоснеж", "серый", "серая", "графит", "антрацит",
        "чёрный", "черный", "бежев", "кремов", "слоновая кость", "зелёный",
        "зеленый", "синий", "синяя", "голуб", "красный", "красная", "жёлтый",
        "желтый", "коричнев", "терракот", "оливк", "бирюз",
    ),
}

STAMP_GARBAGE_RE = re.compile(
    r"(кол\.уч|согласовано|проверил|н\.контр|разраб\.|tebnodi|взам\.\s*инв|"
    r"подп\.\s*дата|общество с ограниченной|расположенного по адресу|"
    r"изм\.\s*№?\s*док|изм\.\s*лист|изм\.\s*внес|\d{2}\.\d{2}\.\d{4}\s+б/н|"
    r"главный инженер|генеральный директор|лист листов|разрешение обозначение|"
    r"составил|платонов|малякина|владиславлева|^наименование$|^объекта$|"
    r"^строительства$|^здания\.?\s*\d*$)",
    re.I,
)

RAL_RE = re.compile(r"\b(?:RAL|NCS)\s*[-:]?\s*[A-Z0-9]{3,8}\b", re.I)
BRAND_RE = re.compile(
    r"\b(?:Tikkurila|Dulux|Caparol|Ceresit(?:\s+CT\s*\d+)?|Marshall|Parade|Alpina|Vetonit|ВД-АК-\d+|ПФ-\d+|КО-\d+)\b",
    re.I,
)
AREA_RE = re.compile(r"(\d+(?:[.,]\d+)?)\s*(?:м2|м²|кв\.?\s*м)", re.I)
LAYERS_RE = re.compile(r"(\d+)\s*(?:сло[йяев]|сл\.)", re.I)
CAN_SIZE_RE = re.compile(r"(\d+(?:[.,]\d+)?)\s*(?:л|литр|кг)\b", re.I)

def is_clean_work_line(text: str) -> bool:
    s = (text or "").strip()
    if len(s) < 5 or STAMP_GARBAGE_RE.search(s):
        return False
    if re.search(r'(уточнен цвет|изменена грунтовка|закрытию грунтом|газосиликатн|температурно-усадочн)', s, re.I):
        return False
    return True

def _matches_any(text: str, words: tuple[str, ...]) -> bool:
    low = (text or "").lower()
    return any(w in low for w in words)

def build_comment_report(cid: int, comment: str, sheet_rows: list[tuple[str, float, str]]) -> dict:
    clean_rows = [(nm, qty, un) for nm, qty, un in sheet_rows if is_clean_work_line(nm)]
    pdf_paint = scan_client_pdf_for_paint(cid)
    if pdf_paint:
        clean_rows = pdf_paint + clean_rows
    paint_rows = [
        (nm, qty, un)
        for nm, qty, un in clean_rows
        if _matches_any(nm, SYNONYMS["paint"])
        or _matches_any(nm, SYNONYMS["primer"])
        or _matches_any(nm, SYNONYMS["putty"])
        or RAL_RE.search(nm)
    ]

    pool_text = " ".join([comment or ""] + [nm for nm, _, _ in (paint_rows or clean_rows)])
    m_layers = LAYERS_RE.search(pool_text)
    layers = max(1, min(5, int(m_layers.group(1)))) if m_layers else 2

    m_can = CAN_SIZE_RE.search(comment or "")
    can_liters = float(m_can.group(1).replace(",", ".")) if m_can else 10.0
    if can_liters <= 0:
        can_liters = 10.0

    # Parse explicit areas from comment and matching rows (no synthetic row*18 stub)
    area_m2 = 0.0
    m_c_area = AREA_RE.search(comment or "")
    if m_c_area:
        area_m2 = float(m_c_area.group(1).replace(",", "."))
    if area_m2 <= 0:
        for nm, qty, un in (paint_rows or clean_rows):
            if "м2" in un.lower() or "м²" in un.lower():
                area_m2 += qty
            else:
                ma = AREA_RE.search(nm)
                if ma:
                    area_m2 += float(ma.group(1).replace(",", "."))
    area_m2 = round(area_m2, 2)

    # Group each detected paint / RAL / brand separately
    groups: list[dict] = []
    source_rows = paint_rows if paint_rows else []
    for nm, qty, un in source_rows:
        ral_hits = sorted(set(m.group(0).upper().replace("  ", " ") for m in RAL_RE.finditer(nm)))
        brand_hits = sorted(set(m.group(0) for m in BRAND_RE.finditer(nm)))
        colors = [cw for cw in SYNONYMS["color_words"] if cw in nm.lower()]
        row_area = qty if ("м2" in un.lower() or "м²" in un.lower()) else 0.0
        if row_area <= 0:
            ma = AREA_RE.search(nm)
            row_area = float(ma.group(1).replace(",", ".")) if ma else 0.0
        # Keep explicit per-row area only; avoid artificial total/N split

        kind = "Грунт" if _matches_any(nm, SYNONYMS["primer"]) else ("Шпаклёвка" if _matches_any(nm, SYNONYMS["putty"]) else "Краска / эмаль")
        rate_per_layer = 0.12
        eff_layers = 1 if kind == "Грунт" else layers
        liters = round(row_area * rate_per_layer * eff_layers, 1) if row_area > 0 else 0.0
        buckets = int((liters + can_liters - 0.001) // can_liters) if liters > 0 else 0
        groups.append({
            "kind": kind,
            "name": nm[:80],
            "brand": ", ".join(brand_hits) or "не указана на листе",
            "ral": ", ".join(ral_hits) or "не указан",
            "color": ", ".join(dict.fromkeys(colors)) or "по ведомости",
            "area_m2": row_area,
            "layers": eff_layers,
            "liters": liters,
            "buckets": buckets,
            "can_liters": can_liters,
        })

    total_liters = round(sum(g["liters"] for g in groups), 1)
    total_buckets = sum(g["buckets"] for g in groups)

    all_rals = sorted({m.group(0).upper().replace("  ", " ") for nm, _, _ in source_rows for m in RAL_RE.finditer(nm)})
    ral_badge = ", ".join(all_rals) if all_rals else "не указан на листе"
    for g in groups:
        if g["ral"] == "не указан" and all_rals and g["kind"] == "Краска / эмаль":
            g["ral"] = f"{all_rals[0]} (с листа)"
    stages = [
        ("Этап 1 · Подготовка и очистка основания", f"Метраж: {area_m2:g} м²" if area_m2 > 0 else "Уточнить метраж м²"),
        ("Этап 2 · Грунтование (1 слой, 0.12 л/м²)", f"{round(area_m2 * 0.12, 1):g} л" if area_m2 > 0 else "Нет метража"),
        (f"Этап 3 · Окраска ({layers} сл., 0.12 л/м² на слой)", f"{total_liters:g} л ({total_buckets} вед. по {can_liters:g} л)" if total_liters > 0 else "Нет позиций краски или м²"),
        ("Этап 4 · Оттенки RAL (в т.ч. 1 этаж) и приёмка", f"{ral_badge} · поз.: {len(groups)}"),
    ]

    if groups:
        tr_html = "".join(
            "<tr>"
            f"<td>{html.escape(g['kind'])}<br><small style='color:#475569;'>{html.escape(g['name'])}</small></td>"
            f"<td><b>{html.escape(g['brand'])}</b></td>"
            f"<td>{html.escape(g['ral'])}<br><small>{html.escape(g['color'])}</small></td>"
            f"<td style='text-align:right;'>{g['area_m2']:g} м²</td>"
            f"<td style='text-align:center;'>{g['layers']}</td>"
            f"<td style='text-align:right;'><b>{g['liters']:g} л</b><br><small>{g['buckets']} вед. × {g['can_liters']:g} л</small></td>"
            "</tr>"
            for g in groups
        )
    else:
        tr_html = (
            "<tr><td colspan='6' style='text-align:center;color:#92400e;padding:12px;'>"
            "На приложенном листе нет строк с маркой краски, RAL или площадью окраски — приложите ведомость отделки или укажите м² и фасовку в комментарии."
            "</td></tr>"
        )

    stage_html = "".join(
        f"<div style='display:flex;justify-content:space-between;padding:5px 0;border-bottom:1px dashed #cbd5e1;font-size:12px;'>"
        f"<span>{html.escape(st)}</span><b>{html.escape(val)}</b></div>"
        for st, val in stages
    )

    report_html = (
        "<div style='margin:12px 0;padding:12px 14px;background:#f8fafc;border:1px solid #cbd5e1;border-radius:10px;font-size:12px;'>"
        f"<div style='font-weight:800;color:#0f766e;margin-bottom:6px;'>ОТЧЁТ ПО КОММЕНТАРИЮ · ОБЪЕКТ #{cid} (СЛОЁВ: {layers} · ТАРА: {can_liters:g} Л)</div>"
        f"{stage_html}"
        "<div style='display:flex;gap:6px;flex-wrap:wrap;align-items:center;margin:8px 0;'><input id='fmFilterInput' type='search' placeholder='Живой фильтр: RAL, ГПС, АПС, СКУД, СКС, кабель...' style='flex:1;min-width:200px;padding:6px 9px;border:1px solid #cbd5e1;border-radius:7px;font-size:12px;'><button type='button' data-fm-chip='' style='padding:5px 8px;border:1px solid #cbd5e1;border-radius:6px;background:#fff;font-size:11px;cursor:pointer;'>Все</button><button type='button' data-fm-chip='краск' style='padding:5px 8px;border:1px solid #cbd5e1;border-radius:6px;background:#fff;font-size:11px;cursor:pointer;'>Краска / RAL</button><button type='button' data-fm-chip='апс' style='padding:5px 8px;border:1px solid #cbd5e1;border-radius:6px;background:#fff;font-size:11px;cursor:pointer;'>АПС / СОУЭ</button><button type='button' data-fm-chip='скуд' style='padding:5px 8px;border:1px solid #cbd5e1;border-radius:6px;background:#fff;font-size:11px;cursor:pointer;'>СКУД / СКС</button><button type='button' data-fm-chip='спринклер' style='padding:5px 8px;border:1px solid #cbd5e1;border-radius:6px;background:#fff;font-size:11px;cursor:pointer;'>ГПС / АУПТ</button><button type='button' data-fm-chip='аоср' style='padding:5px 8px;border:1px solid #cbd5e1;border-radius:6px;background:#fff;font-size:11px;cursor:pointer;'>Монтаж / ИД</button></div><script>(function(){var inp=document.getElementById('fmFilterInput');if(!inp)return;function apply(q){q=(q||'').toLowerCase().trim();document.querySelectorAll('table tbody tr').forEach(function(tr){tr.style.display=!q||tr.textContent.toLowerCase().indexOf(q)!==-1?'':'none';});}inp.addEventListener('input',function(){apply(inp.value);});document.querySelectorAll('[data-fm-chip]').forEach(function(b){b.addEventListener('click',function(){inp.value=b.getAttribute('data-fm-chip')||'';apply(inp.value);});});})();</script><table style='margin-top:10px;font-size:12px;'><thead><tr>"
        "<th>Тип / позиция</th><th>Марка краски</th><th>RAL / цвет</th>"
        "<th style='text-align:right;'>Метраж</th><th style='text-align:center;'>Слоёв</th>"
        "<th style='text-align:right;'>Объём / вёдра</th></tr></thead>"
        f"<tbody>{tr_html}</tbody></table></div>"
    )

    layer_defs = [
        ("Основание (стены / потолок)", "#cbd5e1", "#334155", f"{area_m2:g} м²" if area_m2 > 0 else "по плану этажа"),
        ("Грунт глубокого проникновения · 1 слой", "#fde68a", "#92400e", f"{round(area_m2 * 0.12, 1):g} л" if area_m2 > 0 else "0.12 л/м²"),
    ]
    for sl in range(1, layers + 1):
        first_g = groups[0] if groups else {"brand": "марка с листа", "ral": "RAL", "color": "цвет"}
        lbl = f"Краска · слой {sl} ({first_g['brand']} · {first_g['ral']} · {first_g['color']})"
        per_sl = round(area_m2 * 0.12, 1) if area_m2 > 0 else 0.0
        layer_defs.append((lbl[:54], "#99f6e4", "#115e59", f"{per_sl:g} л" if per_sl > 0 else "0.12 л/м²"))
    h = 38 + len(layer_defs) * 30
    rects = []
    for i, (title_l, fill_c, stroke_c, val_l) in enumerate(layer_defs):
        y = 30 + i * 30
        rects.append(
            f"<rect x='12' y='{y}' width='326' height='22' rx='4' fill='{fill_c}' stroke='{stroke_c}' stroke-width='1.4'/>"
            f"<text x='20' y='{y + 15}' font-size='10' font-weight='600' fill='#0f172a'>{html.escape(title_l)}</text>"
            f"<text x='448' y='{y + 15}' text-anchor='end' font-size='10' font-weight='700' fill='{stroke_c}'>{html.escape(val_l)}</text>"
        )
    svg = (
        f"<svg viewBox='0 0 460 {h}' width='100%' height='{h}' "
        "style='background:#fff;border:1px solid #cbd5e1;border-radius:8px;margin-bottom:10px;font-family:system-ui;'>"
        f"<text x='12' y='18' font-size='10' font-weight='700' fill='#0f766e'>"
        f"Черепаха · Слои окраски #{cid} ({area_m2:g} м² · {layers} сл. · итого {total_liters:g} л / {total_buckets} вед.)</text>"
        + "".join(rects)
        + "</svg>"
    )
    return {"summary_html": report_html, "svg": svg, "clean_rows": source_rows or clean_rows}
