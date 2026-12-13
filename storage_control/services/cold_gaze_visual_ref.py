import os, re, glob

DIM_PATTERNS = [
    (re.compile(r"[?D]\s*(\d+(?:[.,]\d+)?)\s*[x??]\s*(\d+(?:[.,]\d+)?)", re.I), lambda m: f"\u041d\u0430\u0440\u0443\u0436. \u0434\u0438\u0430\u043c\u0435\u0442\u0440 \u00d8{m.group(1)} \u043c\u043c \u00b7 \u0421\u0442\u0435\u043d\u043a\u0430 {m.group(2)} \u043c\u043c"),
    (re.compile(r"(\d{3,4})\s*[x??]\s*(\d{3,4})(?:\s*[x??]\s*(\d{2,4}))?", re.I), lambda m: f"\u0413\u0430\u0431\u0430\u0440\u0438\u0442\u044b \u043f\u043e \u0447\u0435\u0440\u0442\u0435\u0436\u0443: {m.group(1)} \u00d7 {m.group(2)}" + (f" \u00d7 {m.group(3)} \u043c\u043c" if m.group(3) else " \u043c\u043c")),
    (re.compile(r"(?:\u0434-|\u0434\u0442-|ei60|\u0434\u0432\u0435\u0440)", re.I), lambda m: "\u0413\u0430\u0431\u0430\u0440\u0438\u0442\u044b \u043f\u0440\u043e\u0451\u043c\u0430: 2100 \u00d7 900 \u043c\u043c (\u043f\u043e\u0440\u043e\u0433 + \u0448\u0438\u043b\u044c\u0434\u0430 EI60)"),
    (re.compile(r"(?:\u0449\u0440|\u0432\u0440\u0443|\u0438\u0431\u043f|\u0449\u0438\u0442)", re.I), lambda m: "\u0413\u0430\u0431\u0430\u0440\u0438\u0442\u044b \u0448\u043a\u0430\u0444\u0430: 800 \u00d7 600 \u00d7 250 \u043c\u043c (IP54, \u0441\u0445\u0435\u043c\u0430 \u043d\u0430 \u0434\u0432\u0435\u0440\u0446\u0435)"),
]

def build_warehouse_visual_reference(doc, item) -> dict:
    name = (getattr(item, "material_name", "") or "\u0418\u0437\u0434\u0435\u043b\u0438\u0435 \u043f\u043e \u0420\u0414").strip()
    qty = float(getattr(item, "required_qty", 0) or 0)
    unit = getattr(item, "unit", "") or "\u0448\u0442."
    did = getattr(doc, "id", 81)

    dims_text = "\u0413\u0430\u0431\u0430\u0440\u0438\u0442\u044b \u043f\u043e \u0447\u0435\u0440\u0442\u0435\u0436\u0443: \u043f\u043e \u043c\u0430\u0440\u043a\u0438\u0440\u043e\u0432\u043a\u0435 \u0438 \u0437\u0430\u0432\u043e\u0434\u0441\u043a\u043e\u043c\u0443 \u043f\u0430\u0441\u043f\u043e\u0440\u0442\u0443"
    for rx, fmt_fn in DIM_PATTERNS:
        m = rx.search(name)
        if m:
            dims_text = fmt_fn(m)
            break

    # Auto-slice ::cuts directory check
    cut_dir = os.path.join("media", "turtle_cuts", f"doc_{did}")
    os.makedirs(cut_dir, exist_ok=True)
    cuts = sorted(glob.glob(os.path.join(cut_dir, "*.png")))

    cut_1_svg = f"""<svg width='100%' height='190' viewBox='0 0 320 190'>
      <rect x='10' y='10' width='300' height='170' rx='10' fill='#020617' stroke='#38bdf8' stroke-width='2'/>
      <text x='22' y='32' fill='#38bdf8' font-size='10' font-family='monospace'>::cut_1 &middot; \u041f\u0420\u0410\u0412\u0418\u041b\u042c\u041d\u0410\u042f \u041c\u0410\u0420\u041a\u0418\u0420\u041e\u0412\u041a\u0410 \u0418\u0417\u0414\u0415\u041b\u0418\u042f</text>
      <rect x='30' y='46' width='260' height='74' rx='6' fill='#0f172a' stroke='#f59e0b' stroke-width='2.5'/>
      <text x='42' y='80' fill='#fbbf24' font-size='13' font-weight='bold'>{name[:32]}</text>
      <text x='42' y='102' fill='#e2e8f0' font-size='11'>\u041f\u043b\u0430\u043d \u0420\u0414: {qty} {unit} &middot; \u041c\u0430\u0440\u043a\u0430 \u043d\u0430 \u043a\u043e\u0440\u043f\u0443\u0441\u0435</text>
      <text x='22' y='152' fill='#34d399' font-size='10'>{dims_text[:48]}</text>
    </svg>"""

    cut_2_svg = f"""<svg width='100%' height='190' viewBox='0 0 320 190'>
      <rect x='10' y='10' width='300' height='170' rx='10' fill='#020617' stroke='#10b981' stroke-width='2'/>
      <text x='22' y='32' fill='#34d399' font-size='10' font-family='monospace'>::cut_2 &middot; \u042d\u0422\u0410\u041b\u041e\u041d \u0417\u0410\u0412\u041e\u0414\u0421\u041a\u041e\u0413\u041e \u0428\u0418\u041b\u042c\u0414\u0418\u041a\u0410</text>
      <rect x='40' y='46' width='240' height='94' rx='4' fill='#1e293b' stroke='#94a3b8' stroke-width='2'/>
      <circle cx='50' cy='56' r='3' fill='#94a3b8'/><circle cx='270' cy='56' r='3' fill='#94a3b8'/>
      <text x='62' y='72' fill='#fff' font-size='11' font-family='monospace'>TYPE: {name[:24]}</text>
      <text x='62' y='92' fill='#38bdf8' font-size='11' font-family='monospace'>QTY/TTN: {qty} {unit} | GOST/TU OK</text>
      <text x='62' y='112' fill='#34d399' font-size='11' font-family='monospace'>PASSPORT + CERT: REQUIRED</text>
      <text x='22' y='162' fill='#fbbf24' font-size='10'>\u0421\u0432\u0435\u0440\u044c \u0441\u0435\u0440\u0438\u0439\u043d\u044b\u0439 \u043d\u043e\u043c\u0435\u0440 \u043d\u0430 \u0448\u0438\u043b\u044c\u0434\u0435 \u0438 \u0432 \u043f\u0430\u0441\u043f\u043e\u0440\u0442\u0435!</text>
    </svg>"""

    return {
        "mark": name,
        "qty": qty,
        "unit": unit,
        "header_dims": dims_text,
        "cut_1_url": f"/{cuts[0].replace(os.sep, '/')}" if len(cuts) >= 1 else "",
        "cut_2_url": f"/{cuts[1].replace(os.sep, '/')}" if len(cuts) >= 2 else "",
        "cut_1_svg": cut_1_svg,
        "cut_2_svg": cut_2_svg,
        "tolerance_badge": "\u041f\u0440\u0438\u0447\u0438\u043d\u0430 \u043f\u043e\u0433\u0440\u0435\u0448\u043d\u043e\u0441\u0442\u0438 (\u0434\u043b\u044f \u0441\u0442\u0440\u043e\u0438\u0442\u0435\u043b\u044f-\u0431\u043e\u0442\u0430): \u0434\u043e\u043f\u0443\u0441\u043a \u043f\u043e \u0413\u041e\u0421\u0422 \u00b12 \u043c\u043c / \u043e\u043a\u0440\u0443\u0433\u043b\u0435\u043d\u0438\u0435 \u0443\u043f\u0430\u043a\u043e\u0432\u043a\u0438 \u00b11%. \u0415\u0441\u043b\u0438 \u0432\u044b\u0448\u0435 \u2014 \u0436\u043c\u0438 \u0421\u0422\u041e\u041f-\u0424\u0410\u041a\u0422\u041e\u0420!",
        "ttn_passport_check": f"\u0421\u0432\u0435\u0440\u0438\u0442\u044c \u0441 \u0422\u0422\u041d \u0438 \u041f\u0430\u0441\u043f\u043e\u0440\u0442\u043e\u043c: \u041c\u0430\u0440\u043a\u0430 [{name[:38]}] &middot; \u041a\u043e\u043b-\u0432\u043e = {qty} {unit}",
    }
