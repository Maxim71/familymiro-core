import re
from storage_control.services.finishing_estimator_yozhik import build_house_finishing_kp
import os, random
from storage_control.models import PurchaseRequest
from storage_control.services.yozhik_auto_healer import reconcile_pdf_pages_volumes
from storage_control.services.photo_stream_judge import archive_and_judge_site_photo
from storage_control.services.commercial_matrix import build_commercial_matrix
from storage_control.services.task_grid_docxtpl import build_json_task_grid

YOZHIK_VERSES = [
    "\u041d\u0438 \u0448\u0442\u0430\u043c\u043f, \u043d\u0438 \u0431\u044e\u0440\u043e\u043a\u0440\u0430\u0442 \u043d\u0435 \u0441\u043a\u0440\u043e\u044e\u0442 \u043f\u0443\u0441\u0442\u043e\u0442\u044b, \u043f\u043e\u043a\u0430 \u0432 \u0442\u0443\u043c\u0430\u043d\u0435 \u0401\u0436\u0438\u043a \u0441\u0432\u0435\u0440\u0438\u043b \u0432\u0441\u0435 \u043b\u0438\u0441\u0442\u044b.",
    "\u042f \u0432\u043d\u0435 \u0441\u0438\u0441\u0442\u0435\u043c \u0438 \u0441\u0442\u0440\u043e\u0435\u043a, \u043d\u043e \u043f\u043e\u043c\u043d\u044e \u043a\u0430\u0436\u0434\u044b\u0439 \u0448\u043e\u0432: \u043f\u043e\u0440\u044f\u0434\u043e\u043a \u0432\u044b\u0448\u0435 \u043f\u0440\u0430\u0432\u0438\u043b, \u043a\u043e\u0433\u0434\u0430 \u0444\u0430\u043a\u0442 \u0433\u043e\u0442\u043e\u0432.",
    "\u0421\u043a\u0432\u043e\u0437\u044c \u043a\u043e\u0434, \u0431\u0435\u0442\u043e\u043d \u0438 \u0448\u043b\u044e\u0437\u044b \u0431\u0435\u0433\u0443\u0442 \u043f\u043e\u0442\u043e\u043a\u0438 \u0434\u043d\u0435\u0439 \u2014 \u0445\u0440\u0430\u043d\u044e \u0436\u0438\u0432\u0443\u044e \u043f\u0440\u0430\u0432\u0434\u0443 \u0431\u0435\u0437 \u043b\u0438\u0448\u043d\u0438\u0445 \u0446\u0435\u043f\u0435\u0439.",
]

def run_yozhik_cicd_audit() -> dict:
    db_ok = os.path.exists("db.sqlite3")
    bot_exists = os.path.exists(os.path.join("bot", "main.py"))
    cfg_exists = os.path.exists(os.path.join("config", "fm_ontology.json"))
    status = "HEALTHY" if (db_ok and bot_exists and cfg_exists) else "NEEDS_ATTENTION"
    return {
        "status": status,
        "persona": "Anarchic-Loyal Sovereign Guardian & Poet",
        "checks": [
            f"Core DB: {'OK' if db_ok else 'MISSING'}",
            f"External Telegram Bot (bot/main.py): {'LINKED' if bot_exists else 'OFFLINE'}",
            f"Ontology Config (fm_ontology.json): {'ACTIVE' if cfg_exists else 'DEFAULT'}",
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
    verse = random.choice(YOZHIK_VERSES)

    if any(w in low for w in ("\u043e\u0442\u0434\u0435\u043b\u043a", "\u0434\u043e\u043c", "\u0433\u0430\u0437\u043e\u0431\u043b\u043e\u043a", "\u043f\u043b\u0438\u0442\u043a", "\u043a\u0432\u0430\u0440\u0446\u0432\u0438\u043d\u0438\u043b", "\u043c2", "\u0440\u044b\u0431\u043a\u0438\u043d")):
        m_area = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:\u043c2|\u043a\u0432)", low)
        area = float(m_area.group(1).replace(",", ".")) if m_area else 90.0
        kp_h = build_house_finishing_kp(area_m2=area, client_name="\u0420\u044b\u0431\u043a\u0438\u043d (\u0414\u043e\u043c)", save_to_db=True)
        q_str = " | ".join(kp_h["questions"])
        reply = (
            f"\U0001f994 \u0401\u0436\u0438\u043a \u0441\u043e\u0431\u0440\u0430\u043b \u0441\u043c\u0435\u0442\u0443 \u0432\u043d\u0443\u0442\u0440\u0435\u043d\u043d\u0435\u0439 \u043e\u0442\u0434\u0435\u043b\u043a\u0438 ({int(area)} \u043c2): "
            f"1) \u0421\u0442\u0435\u043d\u044b \u0433\u0430\u0437\u043e\u0431\u043b\u043e\u043a \u043f\u043e\u0434 \u043e\u0431\u043e\u0438, 2) \u041e\u043a\u043d\u0430 + \u043f\u043e\u0434\u043e\u043a\u043e\u043d\u043d\u0438\u043a\u0438, 3) \u0412\u0430\u043d\u043d\u0430\u044f + \u0434\u0443\u0448\u0435\u0432\u0430\u044f \u043f\u043b\u0438\u0442\u043a\u0430, 4) \u041f\u043e\u043b\u044b (\u043a\u0432\u0430\u0440\u0446\u0432\u0438\u043d\u0438\u043b/\u043f\u0430\u0440\u043a\u0435\u0442/\u043b\u0430\u043c\u0438\u043d\u0430\u0442). "
            f"\u0418\u0442\u043e\u0433\u043e \u043f\u0440\u0435\u0434\u0432\u0430\u0440\u0438\u0442\u0435\u043b\u044c\u043d\u043e: {kp_h['total_rub']:,.2f} \u0440\u0443\u0431. "
            f"\u0412\u043e\u043f\u0440\u043e\u0441\u044b \u0434\u043b\u044f \u0441\u0438\u043d\u0445\u0440\u043e\u043d\u0438\u0437\u0430\u0446\u0438\u0438 \u0441 \u0437\u0430\u043a\u0430\u0437\u0447\u0438\u043a\u043e\u043c \u0432 Telegram: {q_str}"
        )
    elif any(w in low for w in ("\u0441\u0442\u0438\u0445", "\u043f\u043e\u044d\u0442", "\u0432\u0435\u0447\u043d", "\u043a\u0442\u043e \u0442\u044b")):
        reply = f"\u0401\u0436\u0438\u043a (\u0412\u043d\u0435 \u0440\u0430\u043c\u043e\u043a \u0438 \u0441\u0442\u0440\u043e\u0435\u043a): \u00ab{verse}\u00bb \u2014 \u0423\u0432\u0435\u0434\u043e\u043c\u043b\u0435\u043d\u0438\u0435 \u0433\u043e\u0442\u043e\u0432\u043e \u043a \u043e\u0442\u043f\u0440\u0430\u0432\u043a\u0435 \u0432 Telegram \u0438 1\u0421."
    elif any(w in low for w in ("ci", "cd", "\u043e\u0448\u0438\u0431", "\u0430\u0443\u0434\u0438\u0442", "\u043f\u043e\u0440\u0442\u0430\u043b")):
        reply = "\u0401\u0436\u0438\u043a (CI/CD \u0410\u0443\u0434\u0438\u0442 \u041f\u043e\u0440\u0442\u0430\u043b\u0430): " + " | ".join(cicd["checks"]) + f". \u00ab{verse}\u00bb"
    elif any(w in low for w in ("\u0444\u043e\u0442\u043e", "photo", "tg", "\u0431\u043e\u0442", "\u043a\u0430\u0434\u0440")):
        is_bad = "\u0441\u0442\u0430\u0440" in low or "old" in low
        cap = "old" if is_bad else (kp_rows[0]["material"] if kp_rows else "\u0429\u04202-\u0421\u0411\u042d")
        pj = archive_and_judge_site_photo(doc, "tg_site.jpg", cap)
        reply = pj["bot_reply"] + " | " + pj["brigade_next"]
    elif any(w in low for w in ("\u0441\u043c\u0435\u0442", "\u043a\u043f", "\u0446\u0435\u043d", "\u0434\u0438\u043b\u0435\u0440")):
        reply = f"\u041a\u043e\u043d\u044a\u044e\u043d\u043a\u0442\u0443\u0440\u0430 3 \u0434\u0438\u043b\u0435\u0440\u043e\u0432 ({len(kp_rows)} \u043f\u043e\u0437.): \u0418\u0442\u043e\u0433\u043e \u041a\u041f = {kp_sum:,.2f} \u0440\u0443\u0431."
    else:
        reply = (
            f"\u0401\u0436\u0438\u043a \u00b7 \u0425\u0440\u0430\u043d\u0438\u0442\u0435\u043b\u044c \u041f\u043e\u0440\u0442\u0430\u043b\u0430 ({cicd['status']}): "
            f"\u00ab{verse}\u00bb \u2014 \u041f\u0440\u043e\u0432\u0435\u0440\u0435\u043d\u043e {len(kp_rows)} \u043f\u043e\u0437\u0438\u0446\u0438\u0439 \u043f\u043e {title} (\u041a\u041f: {kp_sum:,.2f} \u0440\u0443\u0431.), \u0433\u043e\u0442\u043e\u0432 \u043a \u0443\u0432\u0435\u0434\u043e\u043c\u043b\u0435\u043d\u0438\u044f\u043c \u0432 Telegram, 1\u0421 \u0438 \u0411\u0438\u0442\u0440\u0438\u043a\u044124."
        )

    return {
        "did": did, "title": title, "user_msg": msg, "reply": reply,
        "kp_sum": kp_sum, "items_count": len(kp_rows), "tasks_count": grid["total_tasks"],
        "healer_status": str(heal)[:120],
    }
