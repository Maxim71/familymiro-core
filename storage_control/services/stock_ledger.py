import hashlib
import json
from datetime import date, datetime, timezone

from django.db import connection, transaction
from storage_control.services.brain_schema import _enable_fk, ensure_brain_schema
from storage_control.services.integration_outbox import emit_integration_event
from storage_control.services.wms_buckets import sync_doc_buckets

RECIPIENT_TYPES = ("member", "foreman", "subcontractor", "organization", "shop_order")

def _now() -> str:
    return datetime.now(timezone.utc).isoformat()

def ensure_allocation_schema() -> None:
    ensure_brain_schema()
    with transaction.atomic():
        with connection.cursor() as cur:
            _enable_fk(cur)
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS bp_stock_allocations (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    doc_id INTEGER NOT NULL,
                    node_id INTEGER NOT NULL,
                    op_kind TEXT NOT NULL CHECK (op_kind IN ('reserve', 'issue_m15')),
                    recipient_type TEXT NOT NULL,
                    recipient_id TEXT NOT NULL,
                    doc_ref TEXT NOT NULL,
                    batch_no TEXT NOT NULL DEFAULT '',
                    supplier TEXT NOT NULL DEFAULT '',
                    valid_until TEXT NOT NULL DEFAULT '',
                    qty REAL NOT NULL,
                    project_qty REAL NOT NULL DEFAULT 0,
                    delta_qty REAL NOT NULL DEFAULT 0,
                    delta_kind TEXT NOT NULL DEFAULT 'exact',
                    reason TEXT NOT NULL DEFAULT '',
                    idempotency_key TEXT NOT NULL UNIQUE,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY (node_id) REFERENCES bp_nodes(id) ON DELETE CASCADE
                );
                """
            )
            cur.execute("PRAGMA table_info(bp_stock_allocations)")
            cols = {r[1] for r in cur.fetchall()}
            for col, ddl in (
                ("project_qty", "REAL NOT NULL DEFAULT 0"),
                ("delta_qty", "REAL NOT NULL DEFAULT 0"),
                ("delta_kind", "TEXT NOT NULL DEFAULT 'exact'"),
                ("reason", "TEXT NOT NULL DEFAULT ''"),
            ):
                if col not in cols:
                    cur.execute(f"ALTER TABLE bp_stock_allocations ADD COLUMN {col} {ddl}")

def _fefo_lots(cur, doc_id: int, node_id: int) -> list[tuple[str, str, str, float]]:
    today = date.today().isoformat()
    cur.execute(
        """
        SELECT batch_no, supplier, valid_until, covered_qty
        FROM bp_quality_docs
        WHERE doc_id = %s AND node_id = %s
        ORDER BY CASE WHEN valid_until = '' THEN 1 ELSE 0 END ASC, valid_until ASC, id ASC
        """,
        [int(doc_id), int(node_id)],
    )
    out = []
    for bno, sup, vexp, qty in cur.fetchall():
        if vexp and vexp < today:
            continue
        out.append((str(bno or ""), str(sup or ""), str(vexp or ""), float(qty or 0.0)))
    return out

def _classify_delta(project_qty: float, issued_fact_qty: float) -> tuple[float, str]:
    delta = round(float(issued_fact_qty) - float(project_qty), 3)
    if delta > 0:
        return delta, "overrun"
    if delta < 0:
        return delta, "saving"
    return 0.0, "exact"

def get_visible_balance(doc_id: int, node_id: int, viewer_id: str = "") -> dict:
    ensure_allocation_schema()
    with connection.cursor() as cur:
        cur.execute("SELECT plan_qty FROM bp_nodes WHERE doc_id = %s AND id = %s", [int(doc_id), int(node_id)])
        prow = cur.fetchone()
        project_qty = round(float(prow[0] or 0.0), 3) if prow else 0.0
        cur.execute(
            "SELECT qty FROM bp_stock_buckets WHERE doc_id = %s AND node_id = %s AND bucket_type = 'available'",
            [int(doc_id), int(node_id)],
        )
        row = cur.fetchone()
        avail = float(row[0] or 0.0) if row else 0.0
        cur.execute(
            "SELECT op_kind, recipient_id, qty FROM bp_stock_allocations WHERE doc_id = %s AND node_id = %s",
            [int(doc_id), int(node_id)],
        )
        issued_total = 0.0
        reserved_own = 0.0
        reserved_others = 0.0
        for kind, rec_id, q in cur.fetchall():
            qf = float(q or 0.0)
            if kind == "issue_m15":
                issued_total += qf
            elif kind == "reserve":
                if viewer_id and str(rec_id) == str(viewer_id):
                    reserved_own += qf
                else:
                    reserved_others += qf
    free_qty = round(max(0.0, avail - issued_total - reserved_others - reserved_own), 3)
    delta_qty, delta_kind = _classify_delta(project_qty, issued_total)
    return {
        "project_qty": project_qty,
        "available_base": round(avail, 3),
        "issued_m15_deducted": round(issued_total, 3),
        "reserved_own": round(reserved_own, 3),
        "free_qty": free_qty,
        "delta_qty": delta_qty,
        "delta_kind": delta_kind,
    }

def allocate_fefo(
    doc_id: int,
    node_id: int,
    op_kind: str,
    recipient_type: str,
    recipient_id: str,
    qty: float,
    doc_ref: str,
    reason: str = "",
    source: str = "web_manager",
) -> dict:
    if op_kind not in ("reserve", "issue_m15"):
        return {"ok": False, "error": "invalid op_kind"}
    if recipient_type not in RECIPIENT_TYPES:
        return {"ok": False, "error": "invalid recipient_type"}
    req_qty = round(float(qty or 0.0), 3)
    if req_qty <= 0:
        return {"ok": False, "error": "qty must be > 0"}

    ensure_allocation_schema()
    sync_doc_buckets(int(doc_id))
    bal = get_visible_balance(int(doc_id), int(node_id), viewer_id=str(recipient_id))
    usable = round(bal["free_qty"] + (bal["reserved_own"] if op_kind == "issue_m15" else 0.0), 3)
    if req_qty > usable:
        return {"ok": False, "error": "insufficient_free_stock", "usable": usable, "balance": bal}

    next_fact = bal["issued_m15_deducted"] + (req_qty if op_kind == "issue_m15" else 0.0)
    delta_qty, delta_kind = _classify_delta(bal["project_qty"], next_fact)
    now = _now()
    idem = hashlib.sha256(
        f"{doc_id}|{node_id}|{op_kind}|{recipient_type}|{recipient_id}|{doc_ref}|{req_qty}".encode("utf-8")
    ).hexdigest()[:32]

    with transaction.atomic():
        with connection.cursor() as cur:
            _enable_fk(cur)
            lots = _fefo_lots(cur, int(doc_id), int(node_id))
            bno, sup, vexp = (lots[0][0], lots[0][1], lots[0][2]) if lots else ("", "", "")
            cur.execute(
                """
                INSERT INTO bp_stock_allocations
                    (doc_id, node_id, op_kind, recipient_type, recipient_id, doc_ref, batch_no, supplier, valid_until, qty, project_qty, delta_qty, delta_kind, reason, idempotency_key, created_at)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                ON CONFLICT (idempotency_key) DO NOTHING
                """,
                [int(doc_id), int(node_id), op_kind, recipient_type, str(recipient_id), str(doc_ref), bno, sup, vexp, req_qty, bal["project_qty"], delta_qty, delta_kind, str(reason or "").strip(), idem, now],
            )
            cur.execute(
                """
                INSERT INTO bp_domain_events
                    (doc_id, idempotency_key, source, event_type, node_id, add_to_journal, add_to_schedule, payload_json, created_at)
                VALUES (%s, %s, %s, %s, %s, 1, 0, %s, %s)
                ON CONFLICT (idempotency_key) DO NOTHING
                """,
                [
                    int(doc_id),
                    f"ev:{idem[:28]}",
                    source,
                    op_kind,
                    int(node_id),
                    json.dumps(
                        {
                            "recipient_type": recipient_type,
                            "recipient_id": str(recipient_id),
                            "doc_ref": str(doc_ref),
                            "batch_no": bno,
                            "supplier": sup,
                            "qty": req_qty,
                            "project_qty": bal["project_qty"],
                            "delta_qty": delta_qty,
                            "delta_kind": delta_kind,
                            "reason": str(reason or "").strip(),
                        },
                        ensure_ascii=False,
                    ),
                    now,
                ],
            )

    emit_integration_event(
        int(doc_id),
        "1c",
        op_kind,
        {"node_id": int(node_id), "doc_ref": str(doc_ref), "recipient_type": recipient_type, "recipient_id": str(recipient_id), "qty": req_qty, "project_qty": bal["project_qty"], "delta_qty": delta_qty, "delta_kind": delta_kind},
    )
    after = get_visible_balance(int(doc_id), int(node_id), viewer_id=str(recipient_id))
    return {"ok": True, "op_kind": op_kind, "doc_ref": str(doc_ref), "batch_no": bno, "supplier": sup, "delta_qty": delta_qty, "delta_kind": delta_kind, "balance": after}
