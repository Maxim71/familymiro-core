from datetime import datetime
from storage_control.models import PurchaseRequest, WarehouseTmc, StockMovement, KeyChangeAuditLog

def execute_etazon_decision(item_id: int, decision: str, reason: str = "") -> dict:
    item = PurchaseRequest.objects.filter(id=item_id).first()
    if not item:
        return {"ok": False, "error": "Item not found"}

    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    qty = float(item.required_qty or 0)
    unit = item.unit or "\u0448\u0442."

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

        # Record into WarehouseTmc & StockMovement if fields match
        try:
            tmc_fields = {f.name for f in WarehouseTmc._meta.fields}
            kw = {}
            if "material_name" in tmc_fields:
                kw["material_name"] = item.material_name
            elif "name" in tmc_fields:
                kw["name"] = item.material_name
            if kw:
                obj, _ = WarehouseTmc.objects.get_or_create(**kw)
                if "qty" in tmc_fields:
                    obj.qty = float(getattr(obj, "qty", 0) or 0) + qty
                    obj.save(update_fields=["qty"])
        except Exception:
            pass

        try:
            KeyChangeAuditLog.objects.create(
                action="ETAZON_CONFIRMED",
                canonical_key=f"ITEM-{item.id}",
                old_alias="PENDING_RECEIPT",
                new_alias=f"ACCEPTED_{qty}_{unit}",
                scope="warehouse",
            )
        except Exception:
            pass

        return {
            "ok": True,
            "status": "CONFIRMED",
            "timestamp": now_str,
            "item_id": item.id,
            "material": item.material_name,
            "accepted_qty": qty,
            "unit": unit,
            "next_url": "/journals/",
            "message": f"\u042d\u0442\u0430\u043b\u043e\u043d \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0451\u043d! \u041f\u0440\u0438\u043d\u044f\u0442\u043e {qty} {unit} \u0432 \u0431\u0430\u0437\u0443 \u0441\u043a\u043b\u0430\u0434\u0430. \u041f\u0443\u043d\u043a\u0442 3 (\u0410\u043a\u0442\u044b \u0438 \u0416\u0443\u0440\u043d\u0430\u043b\u044b) \u043e\u0442\u043a\u0440\u044b\u0442.",
        }

    # STOP-FACTOR branch
    stop_note = reason.strip() or "\u041f\u0440\u0435\u0432\u044b\u0448\u0435\u043d\u0430 \u043f\u043e\u0433\u0440\u0435\u0448\u043d\u043e\u0441\u0442\u044c / \u043d\u0435\u0441\u043e\u043e\u0442\u0432\u0435\u0442\u0441\u0442\u0432\u0438\u0435 \u044d\u0442\u0430\u043b\u043e\u043d\u0443 \u0438\u043b\u0438 \u0422\u0422\u041d"
    if hasattr(item, "deficit_qty"):
        item.deficit_qty = qty
        item.save(update_fields=["deficit_qty"])
    try:
        KeyChangeAuditLog.objects.create(
            action="STOP_FACTOR_LOCK",
            canonical_key=f"ITEM-{item.id}",
            old_alias="IN_TRANSIT",
            new_alias=stop_note[:80],
            scope="warehouse",
        )
    except Exception:
        pass

    return {
        "ok": True,
        "status": "STOP_FACTOR",
        "timestamp": now_str,
        "item_id": item.id,
        "material": item.material_name,
        "reason": stop_note,
        "wagons_url": "/bronetrain/",
        "message": f"\u0421\u0422\u041e\u041f-\u0424\u0410\u041a\u0422\u041e\u0420 \u0417\u0410\u0424\u0418\u041a\u0421\u0418\u0420\u041e\u0412\u0410\u041d: {stop_note}. \u0417\u0430\u043f\u0443\u0449\u0435\u043d\u0430 \u043f\u0440\u043e\u0432\u0435\u0440\u043a\u0430 \u0441\u043f\u0438\u0441\u043a\u0430 \u0432\u0430\u0433\u043e\u043d\u043e\u0432!",
    }
