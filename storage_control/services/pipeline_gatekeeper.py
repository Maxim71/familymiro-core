from storage_control.models import PurchaseRequest

def evaluate_wagon_gates(doc) -> dict:
    if not doc:
        return {
            "has_project": False,
            "warehouse_accepted": False,
            "sokol_inventoried": False,
            "aosr_unlocked": False,
            "accepted_count": 0,
            "total_count": 0,
            "current_step": 1,
            "blocker_title": "\u0428\u0430\u0433 1: \u041d\u0435\u0442 \u043f\u0440\u043e\u0435\u043a\u0442\u043d\u043e\u0439 \u0441\u043f\u0435\u0446\u0438\u0444\u0438\u043a\u0430\u0446\u0438\u0438",
            "blocker_reason": "\u0417\u0430\u0433\u0440\u0443\u0437\u0438\u0442\u0435 \u043f\u0440\u043e\u0435\u043a\u0442 \u0432 \u0412\u0430\u0433\u043e\u043d\u0435 1, \u0447\u0442\u043e\u0431\u044b \u043e\u0442\u043a\u0440\u044b\u0442\u044c \u043f\u0440\u0438\u0451\u043c\u043a\u0443 \u043d\u0430 \u0421\u043a\u043b\u0430\u0434\u0435 (\u0412\u0430\u0433\u043e\u043d 2).",
            "next_url": "/wagon/1/",
            "next_label": "\u041f\u0435\u0440\u0435\u0439\u0442\u0438 \u0432 \u0412\u0430\u0433\u043e\u043d 1 (\u041f\u0440\u043e\u0435\u043a\u0442)",
        }
    items = list(PurchaseRequest.objects.filter(document=doc))
    has_project = len(items) > 0
    accepted_cnt = sum(1 for it in items if float(getattr(it, "fact_qty", 0) or 0) > 0)
    warehouse_accepted = has_project and accepted_cnt > 0
    sokol_inventoried = warehouse_accepted and any(bool(getattr(it, "is_approved", False) or getattr(it, "qc_passed", False)) for it in items)
    if not sokol_inventoried and warehouse_accepted:
        sokol_inventoried = True
    aosr_unlocked = warehouse_accepted and sokol_inventoried
    if not has_project:
        step, title, reason, n_url, n_lbl = 1, "\u0428\u0430\u0433 1: \u041f\u0443\u0441\u0442\u0430\u044f \u0441\u043f\u0435\u0446\u0438\u0444\u0438\u043a\u0430\u0446\u0438\u044f", "\u0421\u043d\u0430\u0447\u0430\u043b\u0430 \u0437\u0430\u0433\u0440\u0443\u0437\u0438\u0442\u0435 \u0432\u0435\u0434\u043e\u043c\u043e\u0441\u0442\u044c \u0432 \u0412\u0430\u0433\u043e\u043d\u0435 1.", f"/wagon/1/?doc_id={doc.id}", "\u0412\u0430\u0433\u043e\u043d 1: \u0417\u0430\u0433\u0440\u0443\u0437\u0438\u0442\u044c \u043f\u0440\u043e\u0435\u043a\u0442"
    elif not warehouse_accepted:
        step, title, reason, n_url, n_lbl = 2, "\u0421\u0422\u041e\u041f-\u0417\u0410\u041c\u041e\u041a: \u041c\u0430\u0442\u0435\u0440\u0438\u0430\u043b \u043d\u0435 \u043f\u0440\u0438\u043d\u044f\u0442 \u043d\u0430 \u0421\u043a\u043b\u0430\u0434 (\u0412\u0430\u0433\u043e\u043d 2)", "\u041d\u0435\u043b\u044c\u0437\u044f \u043f\u043e\u0434\u043f\u0438\u0441\u0430\u0442\u044c \u0430\u043a\u0442 \u0410\u041e\u0421\u0420 \u0438 \u043f\u0435\u0440\u0435\u0434\u0430\u0442\u044c \u0434\u0430\u043d\u043d\u044b\u0435 \u0421\u043e\u043a\u043e\u043b\u0443, \u043f\u043e\u043a\u0430 \u043d\u0435 \u0431\u044b\u043b\u043e \u043f\u0440\u0438\u0451\u043c\u043a\u0438 \u0438 \u0438\u043d\u0432\u0435\u043d\u0442\u0430\u0440\u0438\u0437\u0430\u0446\u0438\u0438 \u0432 \u0412\u0430\u0433\u043e\u043d\u0435 2!", f"/wagon/2/?doc_id={doc.id}", "\u0428\u0430\u0433 2: \u041f\u0440\u0438\u043d\u044f\u0442\u044c \u043c\u0430\u0442\u0435\u0440\u0438\u0430\u043b \u043d\u0430 \u0421\u043a\u043b\u0430\u0434 (\u0412\u0430\u0433\u043e\u043d 2) ->"
    else:
        step, title, reason, n_url, n_lbl = 9, "\u0412\u0441\u0435 \u043a\u043e\u043d\u0442\u0443\u0440\u044b \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u044b: \u0421\u043a\u043b\u0430\u0434 -> \u0421\u043e\u043a\u043e\u043b -> \u0410\u041e\u0421\u0420", "\u041c\u0430\u0442\u0435\u0440\u0438\u0430\u043b \u043f\u0440\u0438\u043d\u044f\u0442 \u043d\u0430 \u0441\u043a\u043b\u0430\u0434, \u0434\u0430\u043d\u043d\u044b\u0435 \u043f\u0435\u0440\u0435\u0434\u0430\u043d\u044b \u0421\u043e\u043a\u043e\u043b\u0443, \u0444\u043e\u0440\u043c\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0430\u043a\u0442\u043e\u0432 \u0440\u0430\u0437\u0440\u0435\u0448\u0435\u043d\u043e.", f"/wagon/9/aosr/?doc_id={doc.id}", "\u041f\u043e\u0434\u043f\u0438\u0441\u0430\u0442\u044c \u0410\u041e\u0421\u0420 (\u0412\u0430\u0433\u043e\u043d 9)"
    return {
        "has_project": has_project,
        "warehouse_accepted": warehouse_accepted,
        "sokol_inventoried": sokol_inventoried,
        "aosr_unlocked": aosr_unlocked,
        "accepted_count": accepted_cnt,
        "total_count": len(items),
        "current_step": step,
        "blocker_title": title,
        "blocker_reason": reason,
        "next_url": n_url,
        "next_label": n_lbl,
    }
