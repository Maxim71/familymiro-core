from collections import defaultdict
import re
from django.core.cache import cache
from storage_control.models import PurchaseRequest
from storage_control.services.canonical_spec_sanitizer import sanitize_spec_item

def reconcile_pdf_pages_volumes(doc_id: int) -> list[tuple[str, float, str]]:
    DocM = PurchaseRequest._meta.get_field("document").related_model
    doc = DocM.objects.filter(id=doc_id).first()
    if not doc:
        return []
    full_txt = "\n".join((p.text or "") for p in doc.pages.all().order_by("page_number"))
    if not full_txt.strip():
        return []
    found = defaultdict(float)
    patterns = [
        (r"(Плит[аы]\s+керамогранитн[аые]+[^\n]{0,60})", "м2"),
        (r"(Шумостоп[^\n]{0,60})", "м2"),
        (r"(Линолеум[^\n]{0,70})", "м2"),
        (r"(Стяжка\s+полусухая[^\n]{0,60})", "м2"),
        (r"(Обмазочная\s+гидроизоляция[^\n]{0,50})", "м2"),
        (r"(Блоки\s+газобетонные[^\n]{0,60})", "м3"),
        (r"(Кирпич[^\n]{0,60})", "м3"),
        (r"(Перемычк[аи][^\n]{0,50})", "шт."),
        (r"(Двер[ьи][^\n]{0,60})", "шт."),
    ]
    for block in full_txt.split("\n\n"):
        areas = [float(a.replace(",", ".")) for a in re.findall(r"(\d{1,5}[.,]\d{1,2})\s*(?:м2|м²|м3|м³)", block)]
        areas = [a for a in areas if a != 45.0 and a > 0.5]
        if not areas:
            continue
        vol = max(areas)
        for pat, unit in patterns:
            m = re.search(pat, block, re.I)
            if m:
                ok, c_nm, _, _ = sanitize_spec_item(m.group(1), vol, unit)
                if ok:
                    found[(c_nm[:85], unit)] += vol
    out = []
    for (nm, u), tot in sorted(found.items(), key=lambda x: -x[1]):
        q_val = round(tot, 2)
        PurchaseRequest.objects.update_or_create(document=doc, material_name=nm, defaults={"required_qty": q_val, "deficit_qty": q_val, "unit": u})
        out.append((nm, q_val, u))
    return out

def auto_heal_document(doc_id: int | None, force: bool = False) -> int:
    if not doc_id:
        return 0
    ckey = f"yozhik_healed_doc_{doc_id}"
    if not force and cache.get(ckey):
        return 0
    seen_norm = {}
    healed_changes = 0
    for r in PurchaseRequest.objects.filter(document_id=doc_id).order_by("id"):
        raw_nm = (r.material_name or "").strip()
        if raw_nm.endswith("/") or "(RAL 7006)" in raw_nm or "RAL 7006/RAL 9011)(" in raw_nm:
            r.delete()
            healed_changes += 1
            continue
        ok, c_nm, c_q, c_u = sanitize_spec_item(raw_nm, float(r.required_qty or 1.0), r.unit)
        if not ok:
            r.delete()
            healed_changes += 1
            continue
        norm_key = (re.sub(r"[^a-zа-я0-9]+", "", c_nm.lower()), c_u.rstrip(".").lower())
        if norm_key in seen_norm:
            r.delete()
            healed_changes += 1
            continue
        seen_norm[norm_key] = r.id
        if c_nm != r.material_name or float(c_q) != float(r.required_qty or 0) or c_u != r.unit:
            r.material_name, r.required_qty, r.deficit_qty, r.unit = c_nm, c_q, c_q, c_u
            r.save()
            healed_changes += 1
    reconcile_pdf_pages_volumes(doc_id)
    cache.set(ckey, True, 3600)
    return healed_changes
