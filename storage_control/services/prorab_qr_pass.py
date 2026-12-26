import os
from storage_control.client_access_adaptive import (
    make_client_access_token,
    verify_client_access_token,
)
from storage_control.models import KeyChangeAuditLog

PRORAB_ALLOWED_PREFIXES = (
    "/wagon/3/",
    "/prorab-cabinet/",
    "/prorab/",
    "/site-issues/",
    "/manager-project/node-photo/",
)

def issue_prorab_kp_invite(
    client_id: int,
    base_url: str = "",
    kp_executed: bool = True,
) -> dict:
    cid = int(client_id)
    if not kp_executed:
        return {"needed": False, "url": "", "bot_text": ""}
    root = (base_url or os.environ.get("PUBLIC_BASE_URL") or "http://localhost:8080").rstrip("/")
    token = make_client_access_token(cid)
    url = f"{root}/wagon/3/?client_id={cid}&prorab_pass={token}"
    KeyChangeAuditLog.objects.update_or_create(
        scope="yozhik_prorab_qr",
        canonical_key=f"PRORAB-{cid}",
        defaults={
            "action": "YOZHIK_QR_PASS_ISSUED",
            "old_alias": "ACTIVE",
            "new_alias": url[:120],
        },
    )
    bot_text = (
        f"Вы назначены исполнителем КП по объекту #{cid}.\n"
        f"Вход в кабинет прораба (ведение объекта и согласование оставшихся КП):\n{url}"
    )
    return {"needed": True, "client_id": cid, "token": token, "url": url, "bot_text": bot_text}

def check_prorab_pass_request(request) -> int | None:
    if not request.path.startswith(PRORAB_ALLOWED_PREFIXES):
        return None
    sess = getattr(request, "session", None)
    q_tok = (request.GET.get("prorab_pass") or "").strip()
    q_cid = (request.GET.get("client_id") or "").strip()

    if q_tok and q_cid.isdigit():
        cid = int(q_cid)
    elif sess and str(sess.get("prorab_pass_cid") or "").isdigit():
        cid = int(sess["prorab_pass_cid"])
        q_tok = q_tok or str(sess.get("prorab_pass_tok") or "")
    else:
        return None

    if not verify_client_access_token(cid, q_tok):
        return None

    rec = KeyChangeAuditLog.objects.filter(
        scope="yozhik_prorab_qr",
        canonical_key=f"PRORAB-{cid}",
    ).first()
    if not rec or rec.old_alias != "ACTIVE":
        return None

    if sess is not None:
        sess["prorab_pass_cid"] = cid
        sess["prorab_pass_tok"] = q_tok
        sess["active_client_id"] = cid
    return cid
