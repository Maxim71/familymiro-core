from storage_control.models import PurchaseRequest, ParsedPage
from storage_control.services.yozhik_auto_healer import reconcile_pdf_pages_volumes
from storage_control.services.photo_stream_judge import archive_and_judge_site_photo
from storage_control.services.commercial_matrix import build_commercial_matrix
from storage_control.services.task_grid_docxtpl import build_json_task_grid

def ask_builder_copilot(doc, user_msg: str = "") -> dict:
    DocM = PurchaseRequest._meta.get_field("document").related_model
    if not doc:
        doc = DocM.objects.order_by("-id").first()
    did = getattr(doc, "id", 80)
    title = getattr(doc, "title", "\u041e\u0431\u044a\u0435\u043a\u0442 \u0420\u0414")
    msg = (user_msg or "").strip()
    low = msg.lower()

    # 1. Brain: Yozhik Auto-Healer check
    heal = reconcile_pdf_pages_volumes(doc) if doc else {}
    # 2. Hands: Commercial KP & Task Grid Deadlines
    kp_rows = build_commercial_matrix(doc)
    kp_sum = round(sum(r["kp_total"] for r in kp_rows), 2)
    grid = build_json_task_grid(doc)

    # 3. Eyes: Photo / Telegram Bot simulation or query routing
    if any(w in low for w in ("\u0444\u043e\u0442\u043e", "photo", "tg", "\u0431\u043e\u0442", "\u043a\u0430\u0434\u0440")):
        is_bad = "\u0441\u0442\u0430\u0440" in low or "old" in low
        cap = "old" if is_bad else (kp_rows[0]["material"] if kp_rows else "\u0429\u04202-\u0421\u0411\u042d")
        pj = archive_and_judge_site_photo(doc, "tg_site.jpg", cap)
        reply = pj["bot_reply"] + " | " + pj["brigade_next"]
    elif any(w in low for w in ("\u0441\u043c\u0435\u0442", "\u043a\u043f", "\u0446\u0435\u043d", "\u0434\u0438\u043b\u0435\u0440")):
        reply = f"\u041a\u043e\u043d\u044a\u044e\u043d\u043a\u0442\u0443\u0440\u0430 \u043f\u043e 3 \u0434\u0438\u043b\u0435\u0440\u0430\u043c \u0433\u043e\u0442\u043e\u0432\u0430 ({len(kp_rows)} \u043f\u043e\u0437.). \u0418\u0442\u043e\u0433\u043e\u0432\u0430\u044f \u0441\u0443\u043c\u043c\u0430 \u041a\u041f: {kp_sum:,.2f} \u0440\u0443\u0431. \u041c\u043e\u0436\u043d\u043e \u0441\u043a\u0430\u0447\u0430\u0442\u044c CSV/Excel \u0441\u043f\u0440\u0430\u0432\u0430."
    elif any(w in low for w in ("\u0430\u043a\u0442", "\u0430\u043e\u0441\u0440", "\u0441\u0434\u0430\u0447", "344")):
        reply = f"\u041f\u043e \u0442\u043e\u043c\u0443 {title} \u043f\u043e\u0434\u0433\u043e\u0442\u043e\u0432\u043b\u0435\u043d\u043e {grid['total_tasks']} \u0437\u0430\u0434\u0430\u0447 \u0438 \u043f\u0440\u0435\u0446\u0435\u0434\u0435\u043d\u0442\u044b \u0410\u041e\u0421\u0420 344/\u043f\u0440. \u0421\u043d\u0430\u0447\u0430\u043b\u0430 \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0434\u0438\u0442\u0435 \u043f\u0440\u0438\u0451\u043c\u043a\u0443 \u043d\u0430 \u0441\u043a\u043b\u0430\u0434\u0435."
    else:
        reply = f"\u0401\u0436\u0438\u043a \u043d\u0430 \u0441\u0432\u044f\u0437\u0438! \u0410\u043a\u0442\u0438\u0432\u043d\u044b\u0439 \u0442\u043e\u043c: {title}. \u0412 \u0440\u0430\u0431\u043e\u0442\u0435 {len(kp_rows)} \u0447\u0438\u0441\u0442\u044b\u0445 \u043f\u043e\u0437\u0438\u0446\u0438\u0439, \u041a\u041f = {kp_sum:,.2f} \u0440\u0443\u0431. \u041f\u0440\u0438\u0448\u043b\u0438\u0442\u0435 \u0444\u043e\u0442\u043e \u0438\u0437 Telegram \u0438\u043b\u0438 \u0432\u044b\u0431\u0435\u0440\u0438\u0442\u0435 \u0434\u0435\u0439\u0441\u0442\u0432\u0438\u0435."

    return {
        "did": did,
        "title": title,
        "user_msg": msg,
        "reply": reply,
        "kp_sum": kp_sum,
        "items_count": len(kp_rows),
        "tasks_count": grid["total_tasks"],
        "healer_status": str(heal)[:120],
    }
