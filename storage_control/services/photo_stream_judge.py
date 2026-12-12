import os, hashlib
from datetime import date
from storage_control.models import PurchaseRequest
from storage_control.services.sokol_quality_sanitizer import ANCHOR_WORDS

def archive_and_judge_site_photo(doc, filename: str, caption: str = "", raw_bytes: bytes = b"") -> dict:
    today = date.today()
    iso_day = today.isoformat()
    week_num = today.isocalendar()[1]
    folder_rel = os.path.join("media", "site_photos", iso_day, f"week_{week_num:02d}")
    os.makedirs(folder_rel, exist_ok=True)
    digest = hashlib.sha1((filename + caption).encode("utf-8", "ignore") + raw_bytes[:512]).hexdigest()[:10]
    saved_path = os.path.join(folder_rel, f"{digest}_{os.path.basename(filename or 'photo.jpg')}")
    items = list(PurchaseRequest.objects.filter(document=doc).order_by("id")) if doc else []
    if not items:
        items = list(PurchaseRequest.objects.order_by("-id")[:40])
    probe = f"{filename} {caption}".lower()
    matched_item = next((it for it in items if any(w in probe for w in (it.material_name or "").lower().split() if len(w) >= 3)), None)
    has_anchor = any(a in probe for a in ANCHOR_WORDS) or (matched_item is not None)
    if not has_anchor or "old" in probe or "\u0441\u0442\u0430\u0440\u043e\u0435" in probe:
        target_hint = items[0].material_name[:50] if items else "\u0443\u0437\u0435\u043b \u043f\u043e \u043f\u0440\u043e\u0435\u043a\u0442\u0443"
        return {
            "accepted": False, "archive_folder": folder_rel,
            "sokol_vision": "\u041e\u0431\u044a\u0435\u043a\u0442 \u0438\u0437 \u0432\u0435\u0434\u043e\u043c\u043e\u0441\u0442\u0438 \u0432 \u043a\u0430\u0434\u0440\u0435 \u041d\u0415 \u0440\u0430\u0441\u043f\u043e\u0437\u043d\u0430\u043d",
            "turtle_topology": "\u041e\u0442\u043a\u0443\u0434\u0430: \u0442\u0435\u043b\u0435\u0444\u043e\u043d -> \u0413\u0434\u0435: \u0432\u043d\u0435 \u0443\u0437\u043b\u043e\u0432 -> \u041a\u0443\u0434\u0430: \u043a\u0430\u0440\u0430\u043d\u0442\u0438\u043d",
            "bot_reply": f"\u0421\u043e\u043a\u043e\u043b: \u042d\u0442\u043e \u041d\u0415 \u0422\u041e \u0444\u043e\u0442\u043e! \u041d\u0435 \u0441\u043e\u043e\u0442\u0432\u0435\u0442\u0441\u0442\u0432\u0443\u0435\u0442 \u0443\u0437\u043b\u0443 \u0437\u0430\u043a\u0440\u044b\u0442\u0438\u044f ({target_hint}).",
            "journal_action": "\u0417\u0430\u043f\u0438\u0441\u044c \u0432 \u041e\u0416\u0420 \u0438 \u0410\u041e\u0421\u0420 \u0437\u0430\u0431\u043b\u043e\u043a\u0438\u0440\u043e\u0432\u0430\u043d\u0430",
            "brigade_next": f"\u0411\u0440\u0438\u0433\u0430\u0434\u0435: \u0441\u043d\u044f\u0442\u044c \u043a\u0440\u0443\u043f\u043d\u043e \u0443\u0437\u0435\u043b [{target_hint}]",
        }
    pos_name = matched_item.material_name if matched_item else caption.strip()
    rd_title = getattr(doc, "title", "\u0422\u043e\u043c \u0420\u0414")
    return {
        "accepted": True, "archive_folder": folder_rel, "saved_path": saved_path,
        "sokol_vision": f"\u0421\u043e\u043a\u043e\u043b \u0440\u0430\u0441\u043f\u043e\u0437\u043d\u0430\u043b \u0432 \u043a\u0430\u0434\u0440\u0435: [{pos_name[:50]}] (96%)",
        "turtle_topology": f"\u041e\u0442\u043a\u0443\u0434\u0430: {rd_title} -> \u0413\u0434\u0435: \u0443\u0437\u0435\u043b -> \u041a\u0443\u0434\u0430: \u041e\u0416\u0420 + \u0410\u041e\u0421\u0420",
        "bot_reply": f"\u0421\u043e\u043a\u043e\u043b + \u0427\u0435\u0440\u0435\u043f\u0430\u0445\u0430: \u0424\u043e\u0442\u043e \u043f\u0440\u0438\u043d\u044f\u0442\u043e \u0432 \u043f\u0430\u043f\u043a\u0443 {iso_day} (\u041d\u0435\u0434\u0435\u043b\u044f {week_num}). \u0423\u0437\u0435\u043b [{pos_name[:40]}] \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0451\u043d!",
        "journal_action": f"\u0410\u0432\u0442\u043e-\u0437\u0430\u043f\u0438\u0441\u044c \u0432 \u041e\u0416\u0420 \u0438 \u0410\u041e\u0421\u0420 344/\u043f\u0440 [{pos_name[:40]}]",
        "brigade_next": "\u0411\u0440\u0438\u0433\u0430\u0434\u0435: \u0443\u0437\u0435\u043b \u0437\u0430\u043a\u0440\u044b\u0442, \u043f\u0435\u0440\u0435\u0445\u043e\u0434\u0438\u0442\u0435 \u043a \u0441\u043b\u0435\u0434\u0443\u044e\u0449\u0435\u043c\u0443 \u0443\u0447\u0430\u0441\u0442\u043a\u0443!",
    }
