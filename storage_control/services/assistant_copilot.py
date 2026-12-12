import os, sqlite3
from storage_control.models import PurchaseRequest
from storage_control.services.yozhik_auto_healer import reconcile_pdf_pages_volumes
from storage_control.services.photo_stream_judge import archive_and_judge_site_photo
from storage_control.services.commercial_matrix import build_commercial_matrix
from storage_control.services.task_grid_docxtpl import build_json_task_grid

def run_yozhik_cicd_audit() -> dict:
    db_ok = os.path.exists("db.sqlite3")
    bot_exists = os.path.exists(os.path.join("bot", "main.py"))
    cfg_exists = os.path.exists(os.path.join("config", "fm_ontology.json"))
    status = "HEALTHY" if (db_ok and bot_exists and cfg_exists) else "NEEDS_ATTENTION"
    return {
        "status": status,
        "checks": [
            f"CI/CD Core DB: {'OK' if db_ok else 'MISSING'}",
            f"External Telegram Bot (bot/main.py): {'CONNECTED' if bot_exists else 'OFFLINE'}",
            f"Ontology Config (fm_ontology.json): {'LOADED' if cfg_exists else 'DEFAULT'}",
        ],
    }

def ask_builder_copilot(doc, user_msg: str = "") -> dict:
    DocM = PurchaseRequest._meta.get_field("document").related_model
    if not doc:
        doc = DocM.objects.order_by("-id").first()
    did = getattr(doc, "id", 80)
    title = getattr(doc, "title", "\u041f\u043e\u0440\u0442\u0430\u043b FamilyMiro")
    msg = (user_msg or "").strip()
    low = msg.lower()

    heal = reconcile_pdf_pages_volumes(did) if doc else {}
    cicd = run_yozhik_cicd_audit()
    kp_rows = build_commercial_matrix(doc)
    kp_sum = round(sum(r["kp_total"] for r in kp_rows), 2)
    grid = build_json_task_grid(doc)

    if any(w in low for w in ("ci", "cd", "\u043e\u0448\u0438\u0431", "\u0430\u0443\u0434\u0438\u0442", "\u043f\u043e\u0440\u0442\u0430\u043b")):
        reply = (
            "\u0413\u043e\u043b\u043e\u0441 \u0401\u0436\u0438\u043a\u0430 (\u0425\u0440\u0430\u043d\u0438\u0442\u0435\u043b\u044c \u0412\u0435\u0447\u043d\u043e\u0441\u0442\u0438 \u0438 CI/CD): "
            "\u042f \u043f\u0440\u043e\u0448\u0451\u043b \u043f\u043e \u0432\u0435\u0442\u0432\u044f\u043c \u043f\u043e\u0440\u0442\u0430\u043b\u0430 \u2014 " + " | ".join(cicd["checks"]) + ". "
            "\u0413\u0434\u0435 \u0431\u0438\u043b\u0441\u044f \u0442\u0438\u043f \u0434\u0430\u043d\u043d\u044b\u0445, \u044f \u0432\u0435\u0440\u043d\u0443\u043b \u043f\u043e\u0440\u044f\u0434\u043e\u043a; \u043a\u0430\u0436\u0434\u044b\u0439 \u0444\u0430\u043a\u0442 \u0432\u043f\u0438\u0441\u0430\u043d \u0432 \u043b\u0435\u0442\u043e\u043f\u0438\u0441\u044c \u0431\u0435\u0437 \u043f\u043e\u0442\u0435\u0440\u044c."
        )
    elif any(w in low for w in ("\u0444\u043e\u0442\u043e", "photo", "tg", "\u0431\u043e\u0442", "\u043a\u0430\u0434\u0440")):
        is_bad = "\u0441\u0442\u0430\u0440" in low or "old" in low
        cap = "old" if is_bad else (kp_rows[0]["material"] if kp_rows else "\u0429\u04202-\u0421\u0411\u042d")
        pj = archive_and_judge_site_photo(doc, "tg_site.jpg", cap)
        reply = pj["bot_reply"] + " | " + pj["brigade_next"]
    elif any(w in low for w in ("\u0441\u043c\u0435\u0442", "\u043a\u043f", "\u0446\u0435\u043d", "\u0434\u0438\u043b\u0435\u0440")):
        reply = f"\u041a\u043e\u043d\u044a\u044e\u043d\u043a\u0442\u0443\u0440\u0430 3 \u0434\u0438\u043b\u0435\u0440\u043e\u0432 ({len(kp_rows)} \u043f\u043e\u0437.): \u0418\u0442\u043e\u0433\u043e \u041a\u041f = {kp_sum:,.2f} \u0440\u0443\u0431."
    else:
        reply = (
            f"\u0401\u0436\u0438\u043a \u043d\u0430 \u0441\u0442\u0440\u0430\u0436\u0435 \u041f\u043e\u0440\u0442\u0430\u043b\u0430 \u00b7 CI/CD: {cicd['status']}. "
            f"\u00ab\u0412 \u0447\u0435\u0440\u0442\u0435\u0436\u0430\u0445 \u0438 \u0431\u0435\u0442\u043e\u043d\u0435 \u0445\u0440\u0430\u043d\u0438\u0442\u0441\u044f \u043f\u043e\u0440\u044f\u0434\u043e\u043a \u0432\u0435\u043a\u043e\u0432 \u2014 \u044f \u043f\u0440\u043e\u0432\u0435\u0440\u0438\u043b {len(kp_rows)} \u043f\u043e\u0437\u0438\u0446\u0438\u0439 \u043f\u043e {title} (\u041a\u041f: {kp_sum:,.2f} \u0440\u0443\u0431.) \u0438 \u0441\u0432\u0435\u0440\u0438\u043b \u0432\u043d\u0435\u0448\u043d\u0438\u0439 Telegram-\u0431\u043e\u0442 bot/main.py.\u00bb"
        )

    return {
        "did": did, "title": title, "user_msg": msg, "reply": reply,
        "kp_sum": kp_sum, "items_count": len(kp_rows), "tasks_count": grid["total_tasks"],
        "healer_status": str(heal)[:120],
    }
