import gzip
import json
from datetime import datetime
from pathlib import Path
from django.conf import settings
from storage_control.models import KeyChangeAuditLog, PortalComposerProfile, PurchaseRequest

def archive_to_binary_vault(client_id: int, reason: str = "Закрыто крестиком") -> str:
    cid = int(client_id)
    prof = PortalComposerProfile.objects.filter(id=cid).first()
    items = list(
        PurchaseRequest.objects.filter(material_name__startswith=f"[#{cid} ").values(
            "material_name", "required_qty", "unit"
        )
    )
    logs = list(
        KeyChangeAuditLog.objects.filter(canonical_key__contains=str(cid))
        .order_by("-id")[:40]
        .values("action", "canonical_key", "old_alias", "new_alias", "scope")
    )
    payload = {
        "client_id": cid,
        "name": prof.customer_name if prof else f"Объект #{cid}",
        "archived_at": datetime.now().isoformat(),
        "reason": reason,
        "items": items,
        "logs": logs,
    }
    vault_dir = Path(settings.MEDIA_ROOT) / "eternity_vault"
    vault_dir.mkdir(parents=True, exist_ok=True)
    bin_path = vault_dir / f"object_{cid}.bin"
    bin_path.write_bytes(gzip.compress(json.dumps(payload, ensure_ascii=False, default=str).encode("utf-8")))

    KeyChangeAuditLog.objects.create(
        action="VAULT_ARCHIVED",
        canonical_key=f"CLIENT-{cid}",
        old_alias=f"BIN:{bin_path.name}",
        new_alias=(reason or "Закрыто крестиком")[:120],
        scope=f"eternity_vault_{cid}",
    )
    from storage_control.services.yozhik_eternity_keeper import yozhik_move_to_eternity
    yozhik_move_to_eternity(cid, "архив движка", reason or "Перенесено Ёжиком в Вечность")
    return str(bin_path)

def has_binary_vault(client_id: int) -> bool:
    bin_path = Path(settings.MEDIA_ROOT) / "eternity_vault" / f"object_{int(client_id)}.bin"
    return bin_path.is_file()

def unpack_binary_vault(client_id: int) -> dict:
    cid = int(client_id)
    bin_path = Path(settings.MEDIA_ROOT) / "eternity_vault" / f"object_{cid}.bin"
    if not bin_path.is_file():
        return {"ok": False, "restored_items": 0}

    payload = json.loads(gzip.decompress(bin_path.read_bytes()).decode("utf-8"))
    saved_name = (payload.get("name") or "").strip()
    if saved_name:
        PortalComposerProfile.objects.filter(id=cid).update(customer_name=saved_name[:120])

    restored_items = 0
    doc_model = PurchaseRequest._meta.get_field("document").related_model
    doc = doc_model.objects.order_by("-id").first()
    if doc:
        for row in payload.get("items") or []:
            mat = (row.get("material_name") or "").strip()[:180]
            if not mat:
                continue
            _, created = PurchaseRequest.objects.get_or_create(
                document=doc,
                material_name=mat,
                defaults={
                    "required_qty": float(row.get("required_qty") or 1.0),
                    "unit": row.get("unit") or "шт.",
                },
            )
            if created:
                restored_items += 1

    KeyChangeAuditLog.objects.create(
        action="VAULT_RESTORED",
        canonical_key=f"CLIENT-{cid}",
        old_alias=f"UNPACK:{bin_path.name}",
        new_alias=f"Восстановлено позиций: {restored_items}",
        scope=f"eternity_vault_{cid}",
    )
    return {"ok": True, "restored_items": restored_items, "name": saved_name}
