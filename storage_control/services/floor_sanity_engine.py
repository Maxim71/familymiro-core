import re

TOLERANCE_RE = re.compile(
    r"(отклонени[ея]|плоскостност|вертикальност|высота типового|"
    r"этажного здания|выполнить с шагом|min\s*[≥>=])",
    re.I,
)
FASTENER_RE = re.compile(
    r"(анкер|ejot|дюбел|болт|гайк|саморез|шуруп|шайб|заклёп|заклеп)",
    re.I,
)
FACADE_ITEM_RE = re.compile(
    r"(анкер|ejot|дюбел|болт|гайк|саморез|шуруп|шайб|заклёп|заклеп|"
    r"кронштейн|профил|утеплит|мембран|кляймер|облицов)",
    re.I,
)
FLOORS_RE = re.compile(r"(\d+)\s*(?:-?\s*ти\s*этаж|этаж(?:а|ей|н)|эт\.)", re.I)

UNIT_PACK_RULES = {
    "т": ("кг", 1000.0),
    "хлыст": ("м", 6.0),
    "лист гкл": ("м2", 3.0),
    "ведро лкм": ("л", 10.0),
}

SMR_RECIPES = (
    ("SMR_AR_PAINTING", re.compile(r"(краск|покрас|окрас|эмал|водоэмульс)", re.I), "м2", "Краска 0.24 л/м² (2 сл.) + грунт 0.12 л/м²"),
    ("SMR_AR_FACADE_INSUL", re.compile(r"(утеплит|минват)", re.I), "м2", "Минвата 1.08 м²/м² + тарельчатый дюбель 6 шт./м²"),
    ("SMR_AR_DRYWALL", re.compile(r"(гкл|гвл|гипсокартон)", re.I), "м2", "Лист 1.08 м²/м² + профиль ПН/ПС 2.8 п.м./м² + саморезы 18 шт./м²"),
    ("SMR_AR_FACADE_SYS", re.compile(r"(анкер|ejot|кронштейн|мембран)", re.I), "шт.", "Расход по шагу крепления + запас +8%"),
)

def normalize_unit_key(unit: str) -> str:
    u = (unit or "шт.").strip().lower()
    if u in ("m", "м", "п.м", "п.м.", "пог.м"):
        return "м"
    if u in ("m2", "м2", "м²", "кв.м"):
        return "м2"
    if u in ("m3", "м3", "м³", "куб.м"):
        return "м3"
    if u in ("t", "т", "тонн"):
        return "т"
    if u in ("шт", "шт."):
        return "шт."
    return u or "шт."

def detect_floors(texts) -> int:
    floors = 1
    for t in texts:
        m = FLOORS_RE.search(str(t or ""))
        if m:
            val = int(m.group(1))
            if 1 <= val <= 120:
                floors = max(floors, val)
    return floors

def diff_revision_items(prev_items: list[dict], curr_items: list[dict]) -> dict:
    prev_map = {str(x.get("name") or "").strip().lower(): float(x.get("qty") or 0.0) for x in prev_items if x.get("name")}
    curr_map = {str(x.get("name") or "").strip().lower(): float(x.get("qty") or 0.0) for x in curr_items if x.get("name")}
    added = [k for k in curr_map if k not in prev_map]
    removed = [k for k in prev_map if k not in curr_map]
    changed = [
        {"name": k, "was": prev_map[k], "now": curr_map[k], "delta": round(curr_map[k] - prev_map[k], 2)}
        for k in curr_map
        if k in prev_map and abs(curr_map[k] - prev_map[k]) > 1e-6
    ]
    return {"added": added, "changed": changed, "removed": removed}

def evaluate_object_items(raw_items: list[dict], extra_texts=(), prev_items: list[dict] | None = None) -> dict:
    tol_texts = list(extra_texts or ())
    clean_raw = []
    pto_items = []
    anomalies = []

    for it in raw_items:
        name = str(it.get("name") or "").strip()
        if not name:
            continue
        mark = str(it.get("mark") or "По плану РД")
        grp = str(it.get("grp") or "")
        unit = normalize_unit_key(str(it.get("unit") or "шт."))
        qty = float(it.get("qty") or 0.0)
        stock = float(it.get("stock") or 0.0)
        price = float(it.get("price") or 0.0)
        if TOLERANCE_RE.search(name):
            tol_texts.append(f"{name} {qty:g} {unit}")
            pto_items.append((name, mark, f"{qty:g} {unit}"))
            continue
        if unit == "т" and FASTENER_RE.search(name):
            anomalies.append(f"Исправлена ед. изм. «т» -> «шт.»: {name[:55]}")
            unit = "шт."
        clean_raw.append((mark, grp, name, unit, qty, stock, price))

    floors = detect_floors(tol_texts + [x[2] for x in clean_raw])
    buy_items = []
    totals_by_unit: dict[str, float] = {}
    sources = {"SHEET": 0, "ENGINE": 0, "MISSING": 0}

    for mark, grp, name, unit, qty, stock, price in clean_raw:
        deficit = max(0.0, round(qty - stock, 2))
        totals_by_unit[unit] = round(totals_by_unit.get(unit, 0.0) + deficit, 2)
        src = "SHEET" if qty > 0 else "MISSING"
        note = "По кратности упаковки"
        recipe_code = ""
        recipe_hint = ""
        for code, rx, _base_u, hint in SMR_RECIPES:
            if rx.search(name):
                recipe_code = code
                recipe_hint = hint
                break
        if floors > 1 and FACADE_ITEM_RE.search(name):
            per_floor = round(qty / floors, 2)
            with_reserve = round(qty * 1.08, 2)
            note = f"1–{floors} эт.: ~{per_floor:g} {unit}/эт. · +8%: {with_reserve:g} {unit}"
            src = "ENGINE"
            if FASTENER_RE.search(name) and unit == "шт." and qty < floors * 150:
                note = f"ПРОВЕРИТЬ! Мало на {floors} эт. ({per_floor:g}/эт.); ориентир от {floors * 150} шт."
                anomalies.append(f"Дефицит крепежа на {floors} эт.: {name[:48]} ({qty:g} шт.)")
                pto_items.append((name, f"1–{floors} эт.", f"заявлено {qty:g} шт. (< {floors * 150} шт. на {floors} эт.)"))
        if price <= 0:
            src = "MISSING"
        sources[src] = sources.get(src, 0) + 1
        buy_items.append({
            "mark": mark,
            "grp": grp,
            "name": name,
            "unit": unit,
            "qty": qty,
            "stock": stock,
            "deficit": deficit,
            "note": note,
            "source": src,
            "recipe_code": recipe_code,
            "recipe_hint": recipe_hint,
        })

    delta = diff_revision_items(prev_items or [], buy_items) if prev_items is not None else {"added": [], "changed": [], "removed": []}
    return {
        "floors": floors,
        "buy_items": buy_items,
        "pto_items": pto_items,
        "totals_by_unit": totals_by_unit,
        "sources": sources,
        "anomalies": anomalies,
        "delta": delta,
    }
