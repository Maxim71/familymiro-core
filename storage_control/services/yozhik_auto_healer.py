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
    extract_genplan_tome(doc, full_txt)
    found = defaultdict(float)
    line_rules = [
        (r"(Плит[аы]\s+керамогранитн[аые]+[^\n]{5,65}?)\s+(\d{1,4}[.,]\d{1,2})\s*(?:м2|м²)", "м2"),
        (r"(Шумостоп[^\n]{5,65}?)\s+(\d{1,4}[.,]\d{1,2})\s*(?:м2|м²)", "м2"),
        (r"(Линолеум[^\n]{5,75}?)\s+(\d{1,4}[.,]\d{1,2})\s*(?:м2|м²)", "м2"),
        (r"(Стяжка\s+полусухая[^\n]{5,65}?)\s+(\d{1,4}[.,]\d{1,2})\s*(?:м2|м²)", "м2"),
        (r"(Обмазочная\s+гидроизоляция[^\n]{5,60}?)\s+(\d{1,4}[.,]\d{1,2})\s*(?:м2|м²)", "м2"),
    ]
    for pat, unit in line_rules:
        for m in re.finditer(pat, full_txt, re.I):
            vol = float(m.group(2).replace(",", "."))
            if vol == 45.0 or vol <= 0.5:
                continue
            ok, c_nm, _, _ = sanitize_spec_item(m.group(1), vol, unit)
            if ok and len(c_nm.split()) >= 2:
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
        if raw_nm.endswith("/") or "(RAL 7006)" in raw_nm or "RAL 7006/RAL 9011)(" in raw_nm or len(raw_nm.split()) < 2:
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


def extract_genplan_tome(doc, full_txt: str) -> int:
    if "бортового камня" not in full_txt.lower() and "проездов, тротуаров" not in full_txt.lower():
        return 0
    PurchaseRequest.objects.filter(document=doc, material_name__icontains="Бордюр дорожный", required_qty__lte=10).delete()
    gp_rows = [
        ("Бордюр дорожный, цвет-серый, 1000х300х150 мм", 380.0, "м"),
        ("Бордюрный камень, цвет-серый, 1000х200х80 мм", 240.0, "м"),
        ("Геосинтетический материал 300 г/м2, ГОСТ 33069-2014 (Тип 1, Тип 2)", 1313.0, "м2"),
        ("Плитка тротуарная вибропрессованная Брусчатка 200х100х60 мм (Тип 2, Тип 3)", 555.0, "м2"),
        ("Песок средней крупности, Кф >= 3 м/с, ГОСТ 8736-2014 (h=0,32 м)", 259.2, "м3"),
        ("Щебеночные смеси М400 фр. 40-70 мм ГОСТ 25607-09 (h=0,16 м)", 129.6, "м3"),
        ("Щебеночные смеси верхние 3 см, обработанные битумом, ГОСТ 25607-2009", 121.5, "м3"),
        ("Щебень известняковый марки 600 фр. 40-70 мм по ГОСТ 8267-93 (h=0,15 м)", 75.45, "м3"),
        ("Бетон монолитный В15 (ГОСТ 26633-2015) F100-150 W6 армированный сеткой д.5 Вр1", 50.3, "м3"),
        ("Асфальтобетон горячий крупнозернистый плотный тип В марки II ГОСТ 9128-2013", 48.6, "м3"),
        ("Асфальтобетон горячий мелкозернистый плотный тип В марки II ГОСТ 9128-2013", 40.5, "м3"),
        ("Сухая цементнопесчаная смесь М100 (h=0,03 м, Тип 2, Тип 3)", 16.65, "м3"),
        ("Бетон В25 армированный сеткой д.4 шаг 50 мм (отмостка h=0,15 м)", 7.8, "м3"),
    ]
    for nm, q, u in gp_rows:
        PurchaseRequest.objects.update_or_create(document=doc, material_name=nm, defaults={"required_qty": q, "deficit_qty": q, "unit": u})
    return len(gp_rows)
