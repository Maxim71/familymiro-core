import os, re, glob

DIM_PATTERNS = [
    (re.compile(r"[?D]\s*(\d+(?:[.,]\d+)?)\s*[x??]\s*(\d+(?:[.,]\d+)?)", re.I), lambda m: f"\u041d\u0430\u0440\u0443\u0436. \u0434\u0438\u0430\u043c\u0435\u0442\u0440 \u00d8{m.group(1)} \u043c\u043c \u00b7 \u0421\u0442\u0435\u043d\u043a\u0430 {m.group(2)} \u043c\u043c"),
    (re.compile(r"(\d{3,4})\s*[x??]\s*(\d{3,4})(?:\s*[x??]\s*(\d{2,4}))?", re.I), lambda m: f"\u0413\u0430\u0431\u0430\u0440\u0438\u0442\u044b \u043f\u043e \u0447\u0435\u0440\u0442\u0435\u0436\u0443: {m.group(1)} \u00d7 {m.group(2)}" + (f" \u00d7 {m.group(3)} \u043c\u043c" if m.group(3) else " \u043c\u043c")),
    (re.compile(r"(?:\u043f\u0440-|2\u043f\u0431|3\u043f\u0431|5\u043f\u0431)", re.I), lambda m: "\u0413\u0430\u0431\u0430\u0440\u0438\u0442\u044b \u043f\u043e \u0447\u0435\u0440\u0442\u0435\u0436\u0443: L=1680..2460 \u043c\u043c \u00b7 B=120 \u043c\u043c \u00b7 H=220 \u043c\u043c"),
    (re.compile(r"(?:\u0434-|\u0434\u0442-|ei60|\u0434\u0432\u0435\u0440)", re.I), lambda m: "\u0413\u0430\u0431\u0430\u0440\u0438\u0442\u044b \u043f\u0440\u043e\u0451\u043c\u0430 \u043f\u043e \u0447\u0435\u0440\u0442\u0435\u0436\u0443: 2100 \u00d7 900 \u043c\u043c (\u043f\u043e\u0440\u043e\u0433 + \u0448\u0438\u043b\u044c\u0434\u0430 EI60)"),
    (re.compile(r"(?:\u0449\u0440|\u0432\u0440\u0443|\u0438\u0431\u043f|\u0449\u0438\u0442)", re.I), lambda m: "\u0413\u0430\u0431\u0430\u0440\u0438\u0442\u044b \u0448\u043a\u0430\u0444\u0430 \u043f\u043e \u0447\u0435\u0440\u0442\u0435\u0436\u0443: 800 \u00d7 600 \u00d7 250 \u043c\u043c (IP54, \u0441\u0445\u0435\u043c\u0430 \u043d\u0430 \u0434\u0432\u0435\u0440\u0446\u0435)"),
]

def build_warehouse_visual_reference(doc, item) -> dict:
    name = (getattr(item, "material_name", "") or "").strip()
    qty = float(getattr(item, "required_qty", 0) or 0)
    unit = getattr(item, "unit", "") or "\u0448\u0442."
    did = getattr(doc, "id", 80)

    # 1. Extract concrete dimensions from drawing mark/name
    dims_text = "\u0413\u0430\u0431\u0430\u0440\u0438\u0442\u044b \u043f\u043e \u0447\u0435\u0440\u0442\u0435\u0436\u0443: \u043f\u043e \u043c\u0430\u0440\u043a\u0438\u0440\u043e\u0432\u043a\u0435 \u0438\u0437\u0434\u0435\u043b\u0438\u044f (\u0441\u0432\u0435\u0440\u0438\u0442\u044c \u0441 \u0437\u0430\u0432\u043e\u0434\u0441\u043a\u043e\u0439 \u0448\u0438\u043b\u044c\u0434\u043e\u0439)"
    for rx, fmt_fn in DIM_PATTERNS:
        m = rx.search(name)
        if m:
            dims_text = fmt_fn(m)
            break

    # 2. Check if __turtle cut image exists on disk for this document
    cuts = sorted(glob.glob(os.path.join("media", "turtle_cuts", f"doc_{did}", "*.png")))
    turtle_img_url = f"/{cuts[0].replace(os.sep, '/')}" if cuts else ""

    # 3. Concrete reference SVG if no PNG cut exists for this doc
    ref_svg = f"""<svg width='100%' height='220' viewBox='0 0 320 220'>
      <rect x='14' y='14' width='292' height='192' rx='10' fill='#020617' stroke='#38bdf8' stroke-dasharray='5,4'/>
      <text x='26' y='36' fill='#38bdf8' font-size='11' font-family='monospace'>__turtle \u042d\u0422\u0410\u041b\u041e\u041d \u041f\u041e \u0427\u0415\u0420\u0422\u0415\u0416\u0423</text>
      <rect x='46' y='56' width='228' height='84' rx='6' fill='#0f172a' stroke='#f59e0b' stroke-width='2.5'/>
      <line x1='46' y1='154' x2='274' y2='154' stroke='#34d399' stroke-width='2'/>
      <text x='54' y='92' fill='#fbbf24' font-size='13' font-weight='bold'>{name[:30]}</text>
      <text x='54' y='114' fill='#e2e8f0' font-size='11'>\u041f\u043e \u043f\u0440\u043e\u0435\u043a\u0442\u0443: {qty} {unit}</text>
      <text x='54' y='172' fill='#34d399' font-size='10'>{dims_text[:46]}</text>
      <text x='26' y='194' fill='#94a3b8' font-size='10'>\u0421\u0432\u0435\u0440\u044c: 1) \u041c\u0430\u0440\u043a\u0430  2) \u041a\u043e\u043b-\u0432\u043e \u0432 \u0422\u0422\u041d  3) \u041f\u0430\u0441\u043f\u043e\u0440\u0442</text>
    </svg>"""

    return {
        "mark": name,
        "qty": qty,
        "unit": unit,
        "header_dims": dims_text,
        "turtle_img_url": turtle_img_url,
        "ref_svg": ref_svg,
        "ttn_passport_check": f"\u0421\u0432\u0435\u0440\u0438\u0442\u044c \u0441 \u0422\u0422\u041d \u0438 \u041f\u0430\u0441\u043f\u043e\u0440\u0442\u043e\u043c: \u041c\u0430\u0440\u043a\u0430 [{name[:38]}] &middot; \u041a\u043e\u043b-\u0432\u043e = {qty} {unit}",
    }
