from storage_control.services.yozhik_auto_healer import auto_heal_document
from storage_control.services.canonical_spec_sanitizer import sanitize_spec_item
from storage_control.models import MaterialPriceCatalog, PurchaseRequest

def sync_all_tomes_prices(query: str = "", doc_id=None, allowed_doc_ids=None) -> dict:
    catalog = list(MaterialPriceCatalog.objects.all())
    DocModel = PurchaseRequest._meta.get_field("document").related_model
    base_docs = DocModel.objects.filter(id__in=allowed_doc_ids) if isinstance(allowed_doc_ids, list) else DocModel.objects.all()
    all_docs = list(base_docs.order_by("-id")[:30])
    reqs_qs = PurchaseRequest.objects.select_related("document").all()
    if doc_id and str(doc_id).isdigit():
        reqs_qs = reqs_qs.filter(document_id=int(doc_id))
    elif all_docs:
        reqs_qs = reqs_qs.filter(document_id=next(iter(all_docs)).id)
    reqs = list(reqs_qs.order_by("id")[:40])
    cards, tot_base, tot_partner, priced_cnt = [], 0.0, 0.0, 0
    for r in reqs:
        ok_s, nm, qty_s, u_s = sanitize_spec_item(r.material_name, float(r.required_qty or 1.0), r.unit)
        if not ok_s:
            continue
        low = nm.lower()
        qty = qty_s
        hit = next((c for c in catalog if c.keyword in low), None)
        bp = float(hit.base_price) if hit else 0.0
        ap = float(hit.analog_price) if hit else 0.0
        if bp > 0:
            priced_cnt += 1
        s_b, s_p = round(bp * qty, 0), round(ap * qty, 0)
        tot_base += s_b
        tot_partner += s_p
        cards.append({
            "name": nm, "qty": qty_s, "unit": u_s,
            "base_price": int(bp), "analog_name": hit.analog_name if hit else "Подбор аналога по прайсу",
            "analog_price": int(ap), "saving": int(max(0, s_b - s_p)),
            "supplier": hit.supplier if hit else "Запрос дилеру (Тула / МО)",
            "is_priced": bp > 0, "tome": r.document.title if r.document else ""
        })
    return {"cards": cards, "all_docs": all_docs, "tot_base": int(tot_base), "tot_partner": int(tot_partner), "tot_saving": int(max(0, tot_base - tot_partner)), "priced_cnt": priced_cnt, "total_cnt": len(cards)}
