import json
from datetime import datetime, timezone

from django.db import connection, transaction
from storage_control.services.brain_schema import _enable_fk, ensure_brain_schema
from storage_control.services.seo_forecast import build_seo_and_forecast
from storage_control.services.wms_buckets import sync_doc_buckets
from storage_control.services.zhuk_turtle_triton_bus import (
    _triton_compute_materials,
    _turtle_verify_between,
)

def _now() -> str:
    return datetime.now(timezone.utc).isoformat()

def ensure_watermark_table() -> None:
    ensure_brain_schema()
    with transaction.atomic():
        with connection.cursor() as cur:
            _enable_fk(cur)
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS bp_bus_watermarks (
                    doc_id INTEGER PRIMARY KEY,
                    last_sig TEXT NOT NULL,
                    triton_state TEXT NOT NULL DEFAULT 'ok',
                    synced_at TEXT NOT NULL
                );
                """
            )

def sync_changed_docs_live() -> dict:
    """?????????? ????????? ??? -> ???????? -> ?????? ?????? ?? ???????????? doc_id ???? ????."""
    ensure_watermark_table()
    synced = 0
    skipped = 0
    with connection.cursor() as cur:
        cur.execute(
            """
            SELECT doc_id,
                   COUNT(*),
                   ROUND(COALESCE(SUM(plan_qty), 0), 3),
                   ROUND(COALESCE(SUM(fact_qty), 0), 3),
                   MAX(updated_at)
            FROM bp_nodes
            WHERE doc_id > 0 AND node_type = 'material'
            GROUP BY doc_id
            ORDER BY doc_id ASC
            """
        )
        docs = cur.fetchall()
        cur.execute("SELECT doc_id, last_sig FROM bp_bus_watermarks")
        marks = {int(d): str(s) for d, s in cur.fetchall()}

    for doc_id, cnt, sum_plan, sum_fact, max_ts in docs:
        sig = f"{cnt}|{sum_plan}|{sum_fact}|{max_ts}"
        if marks.get(int(doc_id)) == sig:
            skipped += 1
            continue
        zhuk = {
            "doc_id": int(doc_id),
            "rebar_hits": [],
            "concrete_grade": "B25",
            "materials_count": int(cnt),
            "plan_total": float(sum_plan or 0),
            "fact_total": float(sum_fact or 0),
        }
        try:
            turtle = _turtle_verify_between(zhuk, "1:100")
            triton = _triton_compute_materials(zhuk, turtle if isinstance(turtle, dict) else {})
            t_state = "ok" if isinstance(triton, dict) else "raw"
        except Exception as exc:
            t_state = f"err:{type(exc).__name__}"

        sync_doc_buckets(int(doc_id))
        build_seo_and_forecast(int(doc_id))
        with transaction.atomic():
            with connection.cursor() as cur:
                _enable_fk(cur)
                cur.execute(
                    """
                    INSERT INTO bp_bus_watermarks (doc_id, last_sig, triton_state, synced_at)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (doc_id) DO UPDATE SET
                        last_sig = excluded.last_sig,
                        triton_state = excluded.triton_state,
                        synced_at = excluded.synced_at
                    """,
                    [int(doc_id), sig, t_state, _now()],
                )
        synced += 1
    return {"synced": synced, "skipped": skipped, "total_docs": len(docs)}
