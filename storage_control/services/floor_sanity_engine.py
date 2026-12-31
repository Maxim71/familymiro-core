import re

TOLERANCE_RE = re.compile(
    r"(отклонени[ея]|плоскостност|вертикальност|высота типового|"
    r"этажного здания|выполнить с шагом|min\s*[≥>=]|^\s*(?:монтаж:\s*)?\d+\s*\(на)",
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

def audit_norm_and_material_mismatches(eval_result: dict) -> list[dict]:
    findings: list[dict] = []
    buy_items = eval_result.get("buy_items") or []
    floors = int(eval_result.get("floors") or 1)

    sheet_rx = re.compile(r"(утеплит|минват|эппс|гкл|гвл|гипсокартон|мембран|пароизол|гидроизол|керамогран|плитк)", re.I)
    concrete_rx = re.compile(r"(бетон|\bв15\b|\bв20\b|\bв25\b|\bв30\b|\bb15\b|\bb25\b|раствор\s+м\d+)", re.I)
    paint_rx = re.compile(r"(краск|покрас|окрас|эмал|водоэмульс|лак\b)", re.I)
    primer_rx = re.compile(r"(грунт|праймер|бетоноконтакт)", re.I)

    has_paint = False
    has_primer = False
    has_insul = False
    has_fastener = False

    for it in buy_items:
        nm = str(it.get("name") or "")
        u = str(it.get("unit") or "").lower()
        q = float(it.get("qty") or 0.0)
        if sheet_rx.search(nm) and u in ("кг", "т"):
            findings.append({
                "code": "SHEET_AS_WEIGHT",
                "severity": "warn",
                "item": nm[:64],
                "detail": f"Листовой/рулонный материал указан в «{u}» ({q:g}) вместо «м2» — проверьте плотность и толщину (СП 71.13330)",
            })
        if concrete_rx.search(nm) and u in ("шт.", "м"):
            findings.append({
                "code": "CONCRETE_UNIT",
                "severity": "warn",
                "item": nm[:64],
                "detail": f"Бетон/раствор указан в «{u}» ({q:g}) вместо «м3» (СП 63.13330)",
            })
        if paint_rx.search(nm):
            has_paint = True
            if u in ("шт.", "м"):
                findings.append({
                    "code": "PAINT_UNIT",
                    "severity": "warn",
                    "item": nm[:64],
                    "detail": f"ЛКМ указан в «{u}» ({q:g}) вместо «л», «кг» или площади окраски «м2»",
                })
        if primer_rx.search(nm):
            has_primer = True
        if re.search(r"(утеплит|минват)", nm, re.I):
            has_insul = True
        if FASTENER_RE.search(nm):
            has_fastener = True

    if has_paint and not has_primer:
        findings.append({
            "code": "MISSING_PRIMER_PAIR",
            "severity": "warn",
            "item": "SMR_AR_PAINTING",
            "detail": "Есть окраска, но в ведомости нет грунтовки (норма ~0.12 л/м2 перед 1-м слоем, СП 71.13330)",
        })
    if has_insul and not has_fastener:
        findings.append({
            "code": "MISSING_INSUL_FASTENERS",
            "severity": "warn",
            "item": "SMR_AR_FACADE_INSUL",
            "detail": f"Есть утеплитель на 1-{floors} эт., но нет тарельчатых дюбелей/анкеров (ориентир ~6 шт./м2)",
        })
    for pto_nm, pto_mark, pto_val in (eval_result.get("pto_items") or []):
        findings.append({
            "code": "TOLERANCE_IN_BOQ",
            "severity": "info",
            "item": str(pto_nm)[:64],
            "detail": f"Выведено из закупки/СМР в контроль ПТО ({pto_mark}: {pto_val})",
        })
    return findings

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

    out = {
        "floors": floors,
        "buy_items": buy_items,
        "pto_items": pto_items,
        "totals_by_unit": totals_by_unit,
        "sources": sources,
        "anomalies": anomalies,
        "delta": delta,
    }
    out["mismatches"] = audit_norm_and_material_mismatches(out)
    return out

def install_purchase_request_guard():
    from django.db.models.signals import pre_save
    from storage_control.models import PurchaseRequest

    if getattr(PurchaseRequest, "_fm_sanity_guard_installed", False):
        return

    floor_rx = re.compile(r"(этажного здания|высота типового этажа)", re.I)
    tol_rx = re.compile(
        r"(отклонение от (?:вертикальности|плоскостности)|^\s*[35]\s*\(на|"
        r"шаг крепления|выполнить с шагом|min\s*[≥>=])",
        re.I,
    )

    class _SkipNonBuyRow(Exception):
        pass

    def _on_pre_save(sender, instance, **kwargs):
        nm = str(getattr(instance, "material_name", "") or "").strip()
        if not nm:
            return
        cid_m = re.match(r"^\[#(\d+)\s", nm)
        cid = int(cid_m.group(1)) if cid_m else 0
        unit = str(getattr(instance, "unit", "") or "").strip()
        qty = float(getattr(instance, "required_qty", 0.0) or 0.0)

        if floor_rx.search(nm):
            if cid > 0:
                from storage_control.ops_models import ObjectStageEvent
                ObjectStageEvent.objects.get_or_create(
                    client_id=cid,
                    stage_action="FLOOR_PASSPORT",
                    defaults={"note": f"Этажность/высота (на этажи): {nm[:140]} ({qty:g} {unit})"},
                )
            if not getattr(instance, "pk", None):
                instance.material_name = f"[+ЛОГИКА] [ЭТАЖ] {nm}"[:180]
            return

        if tol_rx.search(nm):
            if cid > 0:
                from storage_control.ops_models import ObjectStageEvent
                ObjectStageEvent.objects.get_or_create(
                    client_id=cid,
                    stage_action="PTO_TOLERANCE",
                    defaults={"note": f"Допуск ПТО: {nm[:140]} ({qty:g} {unit})"},
                )
            if not getattr(instance, "pk", None):
                instance.material_name = f"[+ЛОГИКА] [ПТО] {nm}"[:180]
            return

        zone_rx = re.compile(r"(лестничн\S*\s+клетк|^\s*лк-\d+|тип\s+траншеи.*см\.\s*лист)", re.I)
        if zone_rx.search(nm):
            if cid > 0:
                from storage_control.ops_models import ObjectStageEvent
                ObjectStageEvent.objects.get_or_create(
                    client_id=cid,
                    stage_action="FLOOR_PASSPORT",
                    defaults={"note": f"Зона/ссылка на лист РД (не склад): {nm[:140]}"},
                )
            if not getattr(instance, "pk", None):
                instance.material_name = f"[+ЛОГИКА] [ЗОНА] {nm}"[:180]
            return

        if re.search(r"\b(дгу|ктп)\b", nm, re.I) and qty in (200.0, 0.4, 6.0, 10.0):
            instance.required_qty = 1.0
            instance.unit = "шт."

        if re.search(r"\b\u0432\u0432\u043e\u0434\s*\d+\b", nm, re.I) and unit.lower() in ("\u043c3", "\u043c\u00b3"):
            instance.required_qty = 1.0
            instance.unit = "\u0448\u0442."

        if unit.upper() in ("Т", "T") and FASTENER_RE.search(nm):
            instance.unit = "шт."

    pre_save.connect(_on_pre_save, sender=PurchaseRequest, weak=False)
    PurchaseRequest._fm_sanity_guard_installed = True
