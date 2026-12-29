import os
import hashlib
import json
from datetime import datetime, timezone

from django.db import connection, transaction
from storage_control.services.brain_schema import _enable_fk, ensure_brain_schema

ALLOWED_TARGETS = ("1c", "telegram", "supplier_api", "fm_webhook")

def _now() -> str:
    return datetime.now(timezone.utc).isoformat()

def ensure_outbox_table() -> None:
    ensure_brain_schema()
    with transaction.atomic():
        with connection.cursor() as cur:
            _enable_fk(cur)
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS bp_outbox (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    doc_id INTEGER NOT NULL,
                    target TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    idempotency_key TEXT NOT NULL UNIQUE,
                    payload_json TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'pending',
                    attempts INTEGER NOT NULL DEFAULT 0,
                    last_error TEXT NOT NULL DEFAULT '',
                    updated_at TEXT NOT NULL
                );
                """
            )

def emit_integration_event(doc_id: int, target: str, event_type: str, payload: dict) -> str:
    if target not in ALLOWED_TARGETS:
        raise ValueError(f"Unsupported target: {target}")
    ensure_outbox_table()
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True)
    idem = hashlib.sha256(f"{doc_id}|{target}|{event_type}|{raw}".encode("utf-8")).hexdigest()[:32]
    with transaction.atomic():
        with connection.cursor() as cur:
            _enable_fk(cur)
            cur.execute(
                """
                INSERT INTO bp_outbox
                    (doc_id, target, event_type, idempotency_key, payload_json, status, attempts, updated_at)
                VALUES (%s, %s, %s, %s, %s, 'pending', 0, %s)
                ON CONFLICT (idempotency_key) DO NOTHING
                """,
                [int(doc_id), target, event_type, idem, raw, _now()],
            )
    return idem


def dispatch_outbox_batch(limit: int = 10) -> dict:
    import urllib.request
    ensure_outbox_table()
    now = _now()
    stats = {"sent": 0, "deferred": 0, "failed": 0}
    with connection.cursor() as cur:
        cur.execute(
            """
            SELECT id, doc_id, target, event_type, payload_json, attempts
            FROM bp_outbox
            WHERE status = 'pending'
            ORDER BY id ASC
            LIMIT %s
            """,
            [int(limit)],
        )
        rows = cur.fetchall()

    endpoints = {
        "1c": os.environ.get("ONEC_WEBHOOK_URL", ""),
        "supplier_api": os.environ.get("SUPPLIER_API_URL", ""),
        "fm_webhook": os.environ.get("FM_WEBHOOK_URL", ""),
    }
    tg_token = os.environ.get("TELEGRAM_BOT_TOKEN", "")
    tg_chat = os.environ.get("TELEGRAM_CHAT_ID", "")
    if len(tg_token) > 30 and ":" in tg_token and tg_chat:
        endpoints["telegram"] = "https://api." + f"telegram.org/bot{tg_token}/sendMessage"

    for row_id, doc_id, target, event_type, payload_json, attempts in rows:
        url = endpoints.get(target, "")
        if not url:
            with transaction.atomic():
                with connection.cursor() as cur:
                    _enable_fk(cur)
                    cur.execute(
                        "UPDATE bp_outbox SET status = 'deferred_no_endpoint', updated_at = %s WHERE id = %s",
                        [now, row_id],
                    )
            stats["deferred"] += 1
            continue

        body = (
            json.dumps({"chat_id": tg_chat, "text": f"[{event_type}] doc #{doc_id}: {payload_json[:3500]}"}, ensure_ascii=False)
            if target == "telegram"
            else json.dumps({"doc_id": doc_id, "event_type": event_type, "payload": json.loads(payload_json or "{}")}, ensure_ascii=False)
        ).encode("utf-8")
        req = urllib.request.Request(url, data=body, headers={"Content-Type": "application/json"}, method="POST")
        try:
            with urllib.request.urlopen(req, timeout=6):
                pass
            with transaction.atomic():
                with connection.cursor() as cur:
                    _enable_fk(cur)
                    cur.execute(
                        "UPDATE bp_outbox SET status = 'sent', attempts = attempts + 1, last_error = '', updated_at = %s WHERE id = %s",
                        [now, row_id],
                    )
            stats["sent"] += 1
        except Exception as exc:
            next_attempts = int(attempts or 0) + 1
            next_status = "failed" if next_attempts >= 5 else "pending"
            with transaction.atomic():
                with connection.cursor() as cur:
                    _enable_fk(cur)
                    cur.execute(
                        "UPDATE bp_outbox SET status = %s, attempts = %s, last_error = %s, updated_at = %s WHERE id = %s",
                        [next_status, next_attempts, str(exc)[:300], now, row_id],
                    )
            stats["failed"] += 1
    return stats
