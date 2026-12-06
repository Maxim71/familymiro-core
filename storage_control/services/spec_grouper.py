import re
from storage_control.models import PurchaseRequest
from storage_control.services.canonical_spec_sanitizer import sanitize_spec_item

CATEGORIES = [
    ("metal", "Металлопрокат и перемычки", ("l 40", "l 50", "l 63", "l 70", "l 75", "l 100", "гост 8509", "гост 103", "пр-", "уголок", "полоса", "швеллер", "арматур", "сетка")),
    ("doors", "Двери, окна и проёмы", ("дверь", "окно", "ворота", "люк ", "дпс", "дпсо")),
    ("floors", "Пирог полов (стяжка → изоляция → покрытие)", ("керамогранит", "линолеум", "шумостоп", "стяжка", "плинтус", "гидроизол")),
    ("wall_pie", "Пирог стен и перегородок (основа → шпатлёвка → грунт → покраска)", ("пазогребн", "блок", "кирпич", "гкл", "перегород", "краска", "шпатл", "шпакл", "грунтовк", "стеклообо", "штукатур", "пирог")),
    ("fasteners", "Крепёж, анкеры и герметики", ("анкер", "герметик", "дюбел", "саморез")),
]

def _wall_layer_order(row: dict) -> int:
    nm = (row["obj"].material_name or "").lower()
    if any(k in nm for k in ("пазогребн", "блок", "кирпич", "гкл", "перегород")):
        return 1
    if any(k in nm for k in ("штукатур", "шпатл", "шпакл", "стеклообо")):
        return 2
    if "грунт" in nm:
        return 3
    return 4

def polish_item_name(nm: str) -> str:
    s = (nm or "").strip()
    if s.startswith("50х5 ГОСТ 103"):
        s = "Полоса стальная " + s
    s = s.replace("пи рогах", "пирогах")
    s = re.sub(r"\.\s*0,01$", "", s)
    s = s.replace(" Внутренняя отделка", "")
    return s.strip()

def deep_scan_missed_pages(doc) -> int:
    if not doc:
        return 0
    added = 0
    for pg in doc.pages.all().order_by("page_number"):
        for raw_ln in (pg.text or "").splitlines():
            ln = " ".join(raw_ln.split())
            m = re.search(r"(?:^|\d{1,3}\s+)((?:ПР-\d+|Д-\d+(?:\.\d+)?|ОК-\d+|В-\d+|Л-\d+|Уголок|Полоса|Швеллер|Дверь|Окно).{4,90}?)\s+(\d{1,3}(?:[.,]\d+)?)(?:\s*(шт\.?|м2|м3|м|кг|т))?(?:\s|$)", ln, re.I)
            if not m:
                continue
            raw_name = polish_item_name(m.group(1))
            if re.match(r"^Д-\d", raw_name, re.I) and "двер" not in raw_name.lower():
                raw_name = "Дверь " + raw_name
            unit = m.group(3) or "шт."
            qty = float(m.group(2).replace(",", "."))
            if qty <= 0 or qty > 500:
                continue
            ok, c_nm, c_q, c_u = sanitize_spec_item(raw_name, qty, unit)
            if ok and not PurchaseRequest.objects.filter(document=doc, material_name__iexact=c_nm).exists():
                PurchaseRequest.objects.create(document=doc, material_name=c_nm, required_qty=c_q, deficit_qty=c_q, unit=c_u)
                added += 1
    return added

def group_ranked_items(ranked_items: list) -> list[dict]:
    buckets = {cid: {"id": cid, "title": title, "rows": []} for cid, title, _ in CATEGORIES}
    buckets["other"] = {"id": "other", "title": "Прочие позиции раздела", "rows": []}
    for r in ranked_items:
        it = r["obj"]
        it.material_name = polish_item_name(it.material_name)
        low = it.material_name.lower()
        placed = False
        for cid, _, kws in CATEGORIES:
            if any(k in low for k in kws):
                buckets[cid]["rows"].append(r)
                placed = True
                break
        if not placed:
            buckets["other"]["rows"].append(r)
    buckets["wall_pie"]["rows"].sort(key=_wall_layer_order)
    return [b for b in buckets.values() if b["rows"]]
