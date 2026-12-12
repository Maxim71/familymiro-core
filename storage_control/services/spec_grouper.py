from storage_control.services.engineering_ontology import classify_engineering_line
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
    added = extract_multiline_doors_and_lintels(doc)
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


def extract_multiline_doors_and_lintels(doc) -> int:
    if not doc:
        return 0
    added = 0
    for pg in doc.pages.all().order_by("page_number"):
        txt = pg.text or ""
        if "\u0432\u0435\u0434\u043e\u043c\u043e\u0441\u0442\u044c \u0437\u0430\u043f\u043e\u043b\u043d\u0435\u043d\u0438\u044f" in txt.lower() or "\u043c\u0430\u0440\u043a\u0430 \u043f\u0440\u043e\u0435\u043c\u0430" in txt.lower():
            chunks = re.split(r"(?=(?:\u0414\u0422?-\d+(?:\.\d+)?|\u041e\u041a-\d+|\u0412-\d+|\u041b-\d+))", txt)
            for ch in chunks:
                m_m = re.match(r"^(\u0414\u0422?-\d+(?:\.\d+)?|\u041e\u041a-\d+|\u0412-\d+|\u041b-\d+)\s+(.{4,180})", " ".join(ch.split()))
                if not m_m:
                    continue
                mark, tail = m_m.group(1), m_m.group(2)
                tail_no_dim = re.sub(r"\d{3,4}\s*[\u0445x\*]\s*\d{3,4}", " ", tail)
                q_m = re.search(r"(\d{1,3})\s*(?:\u0448\u0442\.?)?(?:\s|$)", tail_no_dim)
                qty = float(q_m.group(1)) if q_m else 1.0
                if not (0 < qty <= 200):
                    continue
                desc = re.sub(r"\s+\d{1,3}\s*(?:\u0448\u0442\.?)?$", "", tail).strip()[:75]
                clean_d = re.sub(r"^\u0434\u0432\u0435\u0440[\u044c\u0438]\s+", "", desc, flags=re.I)
                prefix = "\u0414\u0432\u0435\u0440\u044c " if mark.startswith("\u0414") else ""
                ok, c_nm, c_q, c_u = sanitize_spec_item(f"{prefix}{mark} {clean_d}", qty, "\u0448\u0442.")
                if ok and not PurchaseRequest.objects.filter(document=doc, material_name__iexact=c_nm).exists():
                    PurchaseRequest.objects.create(document=doc, material_name=c_nm, required_qty=c_q, deficit_qty=c_q, unit=c_u)
                    added += 1
        for m_pr in re.finditer(r"(\u041f\u0420-\d+)\s+(.{6,140}?)\s+(\d{1,3})\s+(?:\u0412 \u043a\u043b\u0430\u0434\u043a\u0435|\u0448\u0442)", txt):
            pr_mark, pr_qty = m_pr.group(1), float(m_pr.group(3))
            ex = PurchaseRequest.objects.filter(document=doc, material_name__istartswith=pr_mark + " ").first()
            if ex and float(ex.required_qty or 0) != pr_qty:
                ex.required_qty = pr_qty
                ex.deficit_qty = pr_qty
                ex.save(update_fields=["required_qty", "deficit_qty"])
    return added


def deep_scan_missed_pages(doc):
    from storage_control.models import PurchaseRequest
    from storage_control.services.engineering_ontology import classify_engineering_line
    for pg in doc.pages.all():
        for raw in (pg.text or "").splitlines():
            item = classify_engineering_line(raw)
            if not item or not item["mark"]:
                continue
            mk = item["mark"]
            if item["discipline"] == "doors_windows" and not mk.lower().startswith("\u0434\u0432\u0435\u0440"):
                tname = f"\u0414\u0432\u0435\u0440\u044c {item['name']}"
            else:
                tname = item["name"]
            ex = PurchaseRequest.objects.filter(document=doc, material_name__istartswith=mk + " ").first()
            if ex:
                ex.required_qty = item["qty"]
                ex.deficit_qty = item["qty"]
                ex.save(update_fields=["required_qty", "deficit_qty"])
            elif not PurchaseRequest.objects.filter(document=doc, material_name__istartswith=tname[:18]).exists():
                PurchaseRequest.objects.create(document=doc, material_name=tname, required_qty=item["qty"], deficit_qty=item["qty"], unit=item["unit"])
    return PurchaseRequest.objects.filter(document=doc).count()

# fixed deep_scan_missed_pages
