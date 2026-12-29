from datetime import date, datetime, timezone

from django.db import connection, transaction
from storage_control.services.brain_schema import _enable_fk, ensure_brain_schema

MATRIX = [
    ("fastener", "passport", "sample", "GOST / DIN / SP 16.13330"),
    ("doors_fire", "fire_cert,passport", "full", "FZ-123 / GOST R 57327"),
    ("electric", "cert_conform,fire_cert,passport", "full", "TR TS 004/020 / FZ-123"),
    ("low_current", "cert_conform,fire_cert,passport", "full", "TR TS 020 / TR EAEU 043"),
    ("hvac", "decl_conform,passport", "sample", "SP 60.13330 / TR TS 010"),
    ("plumbing", "decl_conform,passport", "sample", "PP RF 2425 / SP 30.13330"),
    ("metal", "passport", "full", "GOST 8509 / GOST 103"),
    ("concrete", "passport,decl_conform", "full", "GOST 7473 / PP RF 2425"),
    ("masonry", "decl_conform,passport", "sample", "PP RF 2425 / SP 15.13330"),
    ("insulation", "decl_conform,fire_cert,passport", "sample", "PP RF 2425 / FZ-123"),
    ("paint", "passport,fire_cert,sgr", "sample", "PP RF 2425 / FZ-123"),
    ("sitework", "passport", "sample", "GOST 8267 / GOST 8736"),
]

def _now() -> str:
    return datetime.now(timezone.utc).isoformat()

def ensure_qc_schema() -> None:
    ensure_brain_schema()
    with transaction.atomic():
        with connection.cursor() as cur:
            _enable_fk(cur)
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS bp_qc_requirements (
                    category TEXT PRIMARY KEY,
                    required_kinds TEXT NOT NULL,
                    control_mode TEXT NOT NULL,
                    norm_ref TEXT NOT NULL
                );
                """
            )
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS bp_quality_docs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    doc_id INTEGER NOT NULL,
                    node_id INTEGER NOT NULL,
                    doc_kind TEXT NOT NULL,
                    doc_number TEXT NOT NULL,
                    batch_no TEXT NOT NULL DEFAULT '',
                    covered_qty REAL NOT NULL DEFAULT 0,
                    valid_until TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (node_id) REFERENCES bp_nodes(id) ON DELETE CASCADE
                );
                """
            )
            for row in MATRIX:
                cur.execute(
                    """
                    INSERT INTO bp_qc_requirements (category, required_kinds, control_mode, norm_ref)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (category) DO UPDATE SET
                        required_kinds = excluded.required_kinds,
                        control_mode = excluded.control_mode,
                        norm_ref = excluded.norm_ref
                    """,
                    list(row),
                )

def attach_quality_doc(
    doc_id: int,
    node_id: int,
    doc_kind: str,
    doc_number: str,
    covered_qty: float,
    batch_no: str = "",
    valid_until: str = "",
    source: str = "web_manager",
) -> dict:
    ensure_qc_schema()
    now = _now()
    with transaction.atomic():
        with connection.cursor() as cur:
            _enable_fk(cur)
            cur.execute(
                """
                INSERT INTO bp_quality_docs
                    (doc_id, node_id, doc_kind, doc_number, batch_no, covered_qty, valid_until, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                """,
                [int(doc_id), int(node_id), doc_kind.strip(), doc_number.strip(), batch_no.strip(), float(covered_qty), valid_until.strip(), now],
            )
            idem = f"qc:{doc_id}:{node_id}:{doc_kind.strip()}:{doc_number.strip()}"[:32]
            cur.execute(
                """
                INSERT INTO bp_domain_events
                    (doc_id, idempotency_key, source, event_type, node_id, add_to_journal, add_to_schedule, payload_json, created_at)
                VALUES (%s, %s, %s, 'incoming_qc', %s, 1, 0, %s, %s)
                ON CONFLICT (idempotency_key) DO NOTHING
                """,
                [
                    int(doc_id),
                    idem,
                    source,
                    int(node_id),
                    f'{{"doc_kind":"{doc_kind.strip()}","doc_number":"{doc_number.strip()}","covered_qty":{float(covered_qty)}}}',
                    now,
                ],
            )
    return check_node_release(int(doc_id), int(node_id), category="metal")

def check_node_release(doc_id: int, node_id: int, category: str) -> dict:
    ensure_qc_schema()
    today = date.today().isoformat()
    with connection.cursor() as cur:
        cur.execute(
            "SELECT required_kinds, control_mode, norm_ref FROM bp_qc_requirements WHERE category = %s",
            [category],
        )
        req_row = cur.fetchone()
        required = [x.strip() for x in (req_row[0] if req_row else "passport").split(",") if x.strip()]
        cur.execute(
            """
            SELECT doc_kind, covered_qty, valid_until
            FROM bp_quality_docs
            WHERE doc_id = %s AND node_id = %s
            """,
            [int(doc_id), int(node_id)],
        )
        attached = cur.fetchall()
        cur.execute("SELECT fact_qty FROM bp_nodes WHERE id = %s", [int(node_id)])
        frow = cur.fetchone()
        fact_qty = float(frow[0] or 0.0) if frow else 0.0

    valid_by_kind = {}
    for kind, qty, valid_until in attached:
        if valid_until and valid_until < today:
            continue
        valid_by_kind[kind] = valid_by_kind.get(kind, 0.0) + float(qty or 0.0)

    missing = [k for k in required if k not in valid_by_kind]
    verified_qty = min(valid_by_kind[k] for k in required) if not missing else 0.0
    releasable = min(fact_qty, verified_qty)
    return {
        "node_id": int(node_id),
        "category": category,
        "required": required,
        "missing": missing,
        "fact_qty": fact_qty,
        "verified_qty": verified_qty,
        "releasable_to_work": releasable,
        "status": "approved_for_issue" if not missing and releasable > 0 else "quarantine_v2",
    }
