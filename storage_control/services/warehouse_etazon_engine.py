from datetime import datetime
from storage_control.models import PurchaseRequest, WarehouseTmc, KeyChangeAuditLog

def execute_etazon_decision(item_id: int, decision: str, reason: str = "") -> dict:
    item = PurchaseRequest.objects.filter(id=item_id).first() or PurchaseRequest.objects.order_by("-id").first()
    if not item:
        return {"ok": False, "error": "Item not found"}
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    qty = float(item.required_qty or 0)
    unit = item.unit or "\u0448\u0442."
    doc_id = getattr(getattr(item, "document", None), "id", 80)

    if decision == "confirm":
        upd = []
        if hasattr(item, "fact_qty"):
            item.fact_qty = qty
            upd.append("fact_qty")
        if hasattr(item, "deficit_qty"):
            item.deficit_qty = 0
            upd.append("deficit_qty")
        if upd:
            item.save(update_fields=upd)
        try:
            tmc_fields = {f.name for f in WarehouseTmc._meta.fields}
            kw = {"material_name": item.material_name} if "material_name" in tmc_fields else ({"name": item.material_name} if "name" in tmc_fields else {})
            if kw:
                obj, _ = WarehouseTmc.objects.get_or_create(**kw)
                if "qty" in tmc_fields:
                    obj.qty = float(getattr(obj, "qty", 0) or 0) + qty
                    obj.save(update_fields=["qty"])
        except Exception:
            pass
        try:
            KeyChangeAuditLog.objects.create(
                action="JOURNAL_MATERIAL_ACCEPTED",
                canonical_key=f"DOC-{doc_id}:ITEM-{item.id}",
                old_alias=item.material_name[:60],
                new_alias=f"\u041f\u0440\u0438\u043d\u044f\u0442\u043e \u0432 \u0416\u0412\u041a/\u041e\u0416\u0420: {qty} {unit}",
                scope="journal_work",
            )
        except Exception:
            pass
        return {
            "ok": True, "status": "CONFIRMED", "timestamp": now_str,
            "item_id": item.id, "doc_id": doc_id, "material": item.material_name,
            "next_url": f"/wagon/9/aosr/?doc_id={doc_id}&accepted_item={item.id}",
            "journal_url": f"/journals/?doc_id={doc_id}&accepted_item={item.id}",
        }

    stop_note = reason.strip() or "\u041d\u0435\u0441\u043e\u043e\u0442\u0432\u0435\u0442\u0441\u0442\u0432\u0438\u0435 \u044d\u0442\u0430\u043b\u043e\u043d\u0443 / \u0422\u0422\u041d"
    if hasattr(item, "deficit_qty"):
        item.deficit_qty = qty
        item.save(update_fields=["deficit_qty"])
    try:
        KeyChangeAuditLog.objects.create(action="STOP_FACTOR_LOCK", canonical_key=f"ITEM-{item.id}", old_alias="IN_TRANSIT", new_alias=stop_note[:80], scope="warehouse")
    except Exception:
        pass
    return {"ok": True, "status": "STOP_FACTOR", "next_url": f"/bronetrain/?doc_id={doc_id}"}
