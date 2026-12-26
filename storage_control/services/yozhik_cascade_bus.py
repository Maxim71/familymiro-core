import asyncio
import pathlib
from storage_control.models import KeyChangeAuditLog

def emit_cascade_pulse(client_id: int, stage_action: str, note: str = "") -> None:
    KeyChangeAuditLog.objects.update_or_create(
        scope="engine_cascade",
        canonical_key="ACTIVE_ENGINE_TARGET",
        defaults={
            "action": f"CASCADE_{stage_action.upper()}"[:40],
            "old_alias": str(int(client_id)),
            "new_alias": (note or stage_action)[:120],
        },
    )

async def dispatch_cascade_async(client_id: int, stage_action: str, note: str = "") -> dict:
    await asyncio.to_thread(emit_cascade_pulse, client_id, stage_action, note)
    return {"client_id": int(client_id), "action": stage_action, "synced": True}

def notify_manager_from_zhuk(client_id: int, client_name: str, file_name: str = "") -> None:
    label = f"Клиент сбросил файл: {file_name}" if file_name else "Клиент отправил заявку с витрины"
    KeyChangeAuditLog.objects.create(
        action="ZHUK_CLIENT_DROP",
        canonical_key=f"CLIENT-{int(client_id)}",
        old_alias=(client_name or f"Объект #{client_id}")[:120],
        new_alias=label[:120],
        scope="zhuk_inbox",
    )

def list_unread_zhuk_alerts(limit: int = 6) -> list[dict]:
    rows = KeyChangeAuditLog.objects.filter(
        scope="zhuk_inbox",
        action="ZHUK_CLIENT_DROP",
    ).order_by("-id")[:limit]
    return [
        {
            "id": r.id,
            "client_id": int(r.canonical_key.replace("CLIENT-", "")) if r.canonical_key.startswith("CLIENT-") and r.canonical_key[7:].isdigit() else 0,
            "client_name": r.old_alias,
            "text": r.new_alias,
        }
        for r in rows
    ]

def ack_zhuk_alerts() -> None:
    KeyChangeAuditLog.objects.filter(scope="zhuk_inbox", action="ZHUK_CLIENT_DROP").update(
        action="ZHUK_CLIENT_DROP_READ"
    )
