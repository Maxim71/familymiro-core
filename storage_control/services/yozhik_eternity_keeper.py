from datetime import datetime, timezone
from pathlib import Path
from django.conf import settings
from django.utils.text import get_valid_filename
from storage_control.models import KeyChangeAuditLog, PortalComposerProfile

def _object_folder_name(object_name: str, client_id: int) -> str:
    slug = get_valid_filename((object_name or f"object_{client_id}").strip())[:48]
    return slug or f"object_{int(client_id)}"

def yozhik_move_to_eternity(
    client_id: int,
    kind: str,
    note: str,
    media_file=None,
) -> dict:
    cid = int(client_id)
    prof = PortalComposerProfile.objects.filter(id=cid).first()
    obj_name = (prof.customer_name if prof else f"Объект #{cid}").strip()
    folder_name = _object_folder_name(obj_name, cid)
    ts = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")

    saved_rel = ""
    if media_file:
        safe_file = f"{ts}_{get_valid_filename(Path(media_file.name).name)}"
        dest_dir = Path(settings.MEDIA_ROOT) / "eternity_vault" / "messages" / folder_name
        dest_dir.mkdir(parents=True, exist_ok=True)
        dest_path = dest_dir / safe_file
        with dest_path.open("wb") as fh:
            for chunk in media_file.chunks():
                fh.write(chunk)
        saved_rel = f"messages/{folder_name}/{safe_file}"

    clean_kind = (kind or "видеопослание").strip()[:28]
    clean_note = (note or clean_kind).strip()[:115]
    KeyChangeAuditLog.objects.create(
        action="YOZHIK_MOVED_TO_ETERNITY",
        canonical_key=obj_name[:60],
        old_alias=f"{clean_kind}|{saved_rel}"[:120],
        new_alias=clean_note,
        scope=f"yozhik_eternity_{cid}",
    )
    return {"object_name": obj_name, "folder": folder_name, "file": saved_rel}

def list_eternity_messages(client_id: int) -> list[dict]:
    rows = []
    for lg in KeyChangeAuditLog.objects.filter(scope=f"yozhik_eternity_{int(client_id)}").order_by("-id"):
        parts = (lg.old_alias or "").split("|", 1)
        rows.append({
            "object_name": lg.canonical_key,
            "kind": parts[0] if parts else "запись",
            "file": parts[1] if len(parts) > 1 else "",
            "note": lg.new_alias,
        })
    return rows
