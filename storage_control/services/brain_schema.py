import hashlib
import json
import uuid
from datetime import datetime, timezone

from django.db import connection, transaction

DDL_STATEMENTS = [
    """
    CREATE TABLE IF NOT EXISTS bp_nodes (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        doc_id INTEGER NOT NULL,
        canonical_key TEXT NOT NULL,
        node_type TEXT NOT NULL CHECK (
            node_type IN ('material', 'work', 'bundle', 'constraint', 'evidence', 'schedule_node', 'seo_cluster')
        ),
        title TEXT NOT NULL,
        unit TEXT NOT NULL DEFAULT '',
        plan_qty REAL NOT NULL DEFAULT 0,
        fact_qty REAL NOT NULL DEFAULT 0,
        visibility TEXT NOT NULL DEFAULT 'client' CHECK (
            visibility IN ('public_seo', 'client', 'manager')
        ),
        confidence REAL NOT NULL DEFAULT 0.5,
        human_verified INTEGER NOT NULL DEFAULT 0,
        payload_json TEXT NOT NULL DEFAULT '{}',
        updated_at TEXT NOT NULL,
        UNIQUE (doc_id, canonical_key)
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS bp_synapses (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        doc_id INTEGER NOT NULL,
        src_node_id INTEGER NOT NULL,
        dst_node_id INTEGER NOT NULL,
        relation TEXT NOT NULL CHECK (
            relation IN ('REQUIRES', 'BLOCKS', 'LOGS_TO', 'FEEDS_SEO', 'CORRECTED_BY')
        ),
        weight REAL NOT NULL DEFAULT 1.0,
        updated_at TEXT NOT NULL,
        UNIQUE (src_node_id, dst_node_id, relation),
        FOREIGN KEY (src_node_id) REFERENCES bp_nodes(id) ON DELETE CASCADE,
        FOREIGN KEY (dst_node_id) REFERENCES bp_nodes(id) ON DELETE CASCADE
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS bp_domain_events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        doc_id INTEGER NOT NULL,
        idempotency_key TEXT NOT NULL UNIQUE,
        source TEXT NOT NULL CHECK (
            source IN ('web_manager', 'web_client', 'assistant', 'telegram', 'worker')
        ),
        event_type TEXT NOT NULL,
        node_id INTEGER,
        add_to_journal INTEGER NOT NULL DEFAULT 0,
        add_to_schedule INTEGER NOT NULL DEFAULT 0,
        payload_json TEXT NOT NULL DEFAULT '{}',
        created_at TEXT NOT NULL,
        FOREIGN KEY (node_id) REFERENCES bp_nodes(id) ON DELETE CASCADE
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS bp_engine_runs (
        run_id TEXT PRIMARY KEY,
        doc_id INTEGER NOT NULL,
        source TEXT NOT NULL,
        query_text TEXT NOT NULL DEFAULT '',
        status TEXT NOT NULL CHECK (
            status IN ('queued', 'running', 'done', 'waiting_warehouse', 'failed')
        ),
        wagons_json TEXT NOT NULL DEFAULT '{}',
        assistant_summary TEXT NOT NULL DEFAULT '',
        locked_by TEXT NOT NULL DEFAULT '',
        attempts INTEGER NOT NULL DEFAULT 0,
        updated_at TEXT NOT NULL
    );
    """,
    "CREATE INDEX IF NOT EXISTS idx_bp_nodes_doc ON bp_nodes(doc_id, node_type);",
    "CREATE INDEX IF NOT EXISTS idx_bp_synapses_doc ON bp_synapses(doc_id, relation);",
    "CREATE INDEX IF NOT EXISTS idx_bp_events_doc ON bp_domain_events(doc_id, event_type);",
    "CREATE INDEX IF NOT EXISTS idx_bp_runs_status ON bp_engine_runs(status, updated_at);",
]


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _enable_fk(cur) -> None:
    if connection.vendor == "sqlite":
        cur.execute("PRAGMA foreign_keys = ON;")


def ensure_brain_schema() -> None:
    with transaction.atomic():
        with connection.cursor() as cur:
            _enable_fk(cur)
            for stmt in DDL_STATEMENTS:
                if connection.vendor == "postgresql":
                    stmt = stmt.replace("INTEGER PRIMARY KEY AUTOINCREMENT", "BIGSERIAL PRIMARY KEY")
                    stmt = stmt.replace("REAL", "DOUBLE PRECISION")
                cur.execute(stmt)


def wipe_document_brain(doc_id: int) -> None:
    """????????? ???????: ??? ??????? ?? ????????? -> ?????? ????, ?????????, ??????? ? ???????."""
    ensure_brain_schema()
    with transaction.atomic():
        with connection.cursor() as cur:
            _enable_fk(cur)
            cur.execute("DELETE FROM bp_domain_events WHERE doc_id = %s", [int(doc_id)])
            cur.execute("DELETE FROM bp_synapses WHERE doc_id = %s", [int(doc_id)])
            cur.execute("DELETE FROM bp_nodes WHERE doc_id = %s", [int(doc_id)])
            cur.execute("DELETE FROM bp_engine_runs WHERE doc_id = %s", [int(doc_id)])


def record_fact_atomic(
    doc_id: int,
    canonical_key: str,
    title: str,
    fact_qty: float,
    source: str = "web_manager",
    add_to_journal: bool = True,
    add_to_schedule: bool = False,
) -> str:
    """???? ??????????: ???? -> ???? -> ?????? -> (???????????) ???? ??????? -> ?????? ??????."""
    ensure_brain_schema()
    now = _now()
    idem = hashlib.sha256(
        f"{doc_id}|{canonical_key}|{fact_qty}|{int(add_to_journal)}|{int(add_to_schedule)}".encode("utf-8")
    ).hexdigest()[:32]
    run_id = uuid.uuid4().hex[:12]

    with transaction.atomic():
        with connection.cursor() as cur:
            _enable_fk(cur)
            cur.execute(
                """
                INSERT INTO bp_nodes (doc_id, canonical_key, node_type, title, fact_qty, human_verified, confidence, updated_at)
                VALUES (%s, %s, 'material', %s, %s, 1, 1.0, %s)
                ON CONFLICT (doc_id, canonical_key) DO UPDATE SET
                    fact_qty = excluded.fact_qty,
                    human_verified = 1,
                    confidence = 1.0,
                    updated_at = excluded.updated_at
                """,
                [int(doc_id), canonical_key, title, float(fact_qty), now],
            )
            cur.execute(
                "SELECT id FROM bp_nodes WHERE doc_id = %s AND canonical_key = %s",
                [int(doc_id), canonical_key],
            )
            mat_id = cur.fetchone()[0]

            if add_to_schedule:
                sched_key = f"sched:{canonical_key}"
                cur.execute(
                    """
                    INSERT INTO bp_nodes (doc_id, canonical_key, node_type, title, fact_qty, updated_at)
                    VALUES (%s, %s, 'schedule_node', %s, %s, %s)
                    ON CONFLICT (doc_id, canonical_key) DO UPDATE SET
                        fact_qty = excluded.fact_qty,
                        updated_at = excluded.updated_at
                    """,
                    [int(doc_id), sched_key, title, float(fact_qty), now],
                )
                cur.execute(
                    "SELECT id FROM bp_nodes WHERE doc_id = %s AND canonical_key = %s",
                    [int(doc_id), sched_key],
                )
                sched_id = cur.fetchone()[0]
                cur.execute(
                    """
                    INSERT INTO bp_synapses (doc_id, src_node_id, dst_node_id, relation, weight, updated_at)
                    VALUES (%s, %s, %s, 'LOGS_TO', 1.0, %s)
                    ON CONFLICT (src_node_id, dst_node_id, relation) DO UPDATE SET
                        weight = bp_synapses.weight + 0.1,
                        updated_at = excluded.updated_at
                    """,
                    [int(doc_id), mat_id, sched_id, now],
                )

            cur.execute(
                """
                INSERT INTO bp_domain_events
                    (doc_id, idempotency_key, source, event_type, node_id, add_to_journal, add_to_schedule, payload_json, created_at)
                VALUES (%s, %s, %s, 'fact_recorded', %s, %s, %s, %s, %s)
                ON CONFLICT (idempotency_key) DO NOTHING
                """,
                [
                    int(doc_id),
                    idem,
                    source,
                    mat_id,
                    int(add_to_journal),
                    int(add_to_schedule),
                    json.dumps({"fact_qty": float(fact_qty)}, ensure_ascii=False),
                    now,
                ],
            )
            cur.execute(
                """
                INSERT INTO bp_engine_runs (run_id, doc_id, source, query_text, status, updated_at)
                VALUES (%s, %s, %s, %s, 'queued', %s)
                """,
                [run_id, int(doc_id), source, title, now],
            )
    return run_id
