import os
from datetime import datetime, timezone

from django.db import connection, transaction
from storage_control.services.brain_schema import _enable_fk, ensure_brain_schema
from storage_control.services.ezhik_persona import compose_ezhik_brief

KEY_NAMES = (
    "GEMINI_API_KEY",
    "OPENAI_API_KEY",
    "ANTHROPIC_API_KEY",
    "DEEPSEEK_API_KEY",
    "YANDEX_API_KEY",
    "GIGACHAT_CREDENTIALS",
)

def _ensure_usage_table() -> None:
    ensure_brain_schema()
    with transaction.atomic():
        with connection.cursor() as cur:
            _enable_fk(cur)
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS bp_fm_usage (
                    day TEXT PRIMARY KEY,
                    calls INTEGER NOT NULL DEFAULT 0,
                    est_tokens INTEGER NOT NULL DEFAULT 0
                );
                """
            )

def active_provider() -> str | None:
    for name in KEY_NAMES:
        if os.environ.get(name):
            return name
    return None

def run_fm_brief(doc_id: int, prompt: str, source: str = "web_manager") -> dict:
    _ensure_usage_table()
    brief = compose_ezhik_brief(int(doc_id), prompt, source=source)
    provider = active_provider()
    limit = int(os.environ.get("FM_DAILY_LIMIT", "200"))
    day = datetime.now(timezone.utc).strftime("%Y-%m-%d")

    with connection.cursor() as cur:
        cur.execute("SELECT calls FROM bp_fm_usage WHERE day = %s", [day])
        row = cur.fetchone()
        used = int(row[0]) if row else 0

    if not provider or used >= limit:
        return {
            "mode": "local_zero_token",
            "provider": provider or "none",
            "daily_used": used,
            "daily_limit": limit,
            "text": brief,
        }

    est = max(1, len(brief) // 4)
    with transaction.atomic():
        with connection.cursor() as cur:
            _enable_fk(cur)
            cur.execute(
                """
                INSERT INTO bp_fm_usage (day, calls, est_tokens)
                VALUES (%s, 1, %s)
                ON CONFLICT (day) DO UPDATE SET
                    calls = bp_fm_usage.calls + 1,
                    est_tokens = bp_fm_usage.est_tokens + excluded.est_tokens
                """,
                [day, est],
            )
    return {
        "mode": "provider_ready",
        "provider": provider,
        "daily_used": used + 1,
        "daily_limit": limit,
        "text": brief,
    }
