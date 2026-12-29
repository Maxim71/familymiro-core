from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timezone

from django.db import connection, transaction
from storage_control.services.brain_schema import _enable_fk, ensure_brain_schema
from storage_control.services.quality_gate import check_node_release, ensure_qc_schema

BUCKET_TYPES = ("available", "quarantine", "shortage")

@dataclass
class StockBucket:
    id: str
    doc_id: int
    node_id: int
    title: str
    category: str
    bucket_type: str
    qty: float
    unit: str
    batch_no: str = ""
    warehouse_cell: str = ""
    valid_until: str = ""
    attributes: dict = field(default_factory=dict)

def _now() -> str:
    return datetime.now(timezone.utc).isoformat()

def _detect_category(title: str, rules: list[tuple[str, list[str]]]) -> str:
    low = (title or "").lower()
    for cat, tokens in rules:
        if any(t in low for t in tokens):
            return cat
    return "metal"

def ensure_bucket_schema() -> None:
    ensure_brain_schema()
    ensure_qc_schema()
    with transaction.atomic():
        with connection.cursor() as cur:
            _enable_fk(cur)
            cur.execute(
                """
                CREATE TABLE IF NOT EXISTS bp_stock_buckets (
                    bucket_id TEXT PRIMARY KEY,
                    doc_id INTEGER NOT NULL,
                    node_id INTEGER NOT NULL,
                    category TEXT NOT NULL,
                    bucket_type TEXT NOT NULL CHECK (
                        bucket_type IN ('available', 'quarantine', 'shortage')
                    ),
                    qty REAL NOT NULL DEFAULT 0,
                    unit TEXT NOT NULL DEFAULT '',
                    batch_no TEXT NOT NULL DEFAULT '',
                    warehouse_cell TEXT NOT NULL DEFAULT '',
                    valid_until TEXT NOT NULL DEFAULT '',
                    can_issue_to_v3 INTEGER NOT NULL DEFAULT 0,
                    blocks_aosr INTEGER NOT NULL DEFAULT 0,
                    missing_docs TEXT NOT NULL DEFAULT '',
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY (node_id) REFERENCES bp_nodes(id) ON DELETE CASCADE
                );
                """
            )
            cur.execute("PRAGMA table_info(bp_stock_buckets)")
            existing = {r[1] for r in cur.fetchall()}
            for col in ("batch_no", "warehouse_cell", "valid_until"):
                if col not in existing:
                    cur.execute(
                        f"ALTER TABLE bp_stock_buckets ADD COLUMN {col} TEXT NOT NULL DEFAULT ''"
                    )

def _pick_fefo_lot(cur, doc_id: int, node_id: int) -> tuple[str, str]:
    today = date.today().isoformat()
    cur.execute(
        """
        SELECT batch_no, valid_until
        FROM bp_quality_docs
        WHERE doc_id = %s AND node_id = %s
        ORDER BY CASE WHEN valid_until = '' THEN 1 ELSE 0 END ASC, valid_until ASC, id ASC
        """,
        [int(doc_id), int(node_id)],
    )
    rows = cur.fetchall()
    for batch_no, valid_until in rows:
        if not valid_until or valid_until >= today:
            return str(batch_no or ""), str(valid_until or "")
    if rows:
        return str(rows[0][0] or ""), str(rows[0][1] or "")
    return "", ""

def sync_doc_buckets(doc_id: int) -> dict:
    ensure_bucket_schema()
    now = _now()
    objects: list[StockBucket] = []

    with transaction.atomic():
        with connection.cursor() as cur:
            _enable_fk(cur)
            cur.execute("DELETE FROM bp_stock_buckets WHERE doc_id = %s", [int(doc_id)])
            cur.execute(
                "SELECT category, match_tokens FROM bp_behavior_rules WHERE active = 1 ORDER BY priority ASC"
            )
            rules = [
                (cat, [t.strip().lower() for t in (toks or "").split(",") if t.strip()])
                for cat, toks in cur.fetchall()
            ]
            cur.execute(
                """
                SELECT id, title, unit, plan_qty, fact_qty
                FROM bp_nodes
                WHERE doc_id = %s AND node_type = 'material'
                ORDER BY id ASC
                """,
                [int(doc_id)],
            )
            materials = cur.fetchall()

        for node_id, title, unit, plan_q, fact_q in materials:
            plan_f = float(plan_q or 0.0)
            fact_f = float(fact_q or 0.0)
            cat = _detect_category(title, rules)
            gate = check_node_release(int(doc_id), int(node_id), category=cat)
            avail_q = round(float(gate["releasable_to_work"]), 3)
            quar_q = round(max(0.0, fact_f - avail_q), 3)
            short_q = round(max(0.0, plan_f - fact_f), 3)
            miss_str = ",".join(gate["missing"])

            with connection.cursor() as cur:
                _enable_fk(cur)
                batch_no, valid_until = _pick_fefo_lot(cur, int(doc_id), int(node_id))
                specs = [
                    ("available", avail_q, f"V2-{cat.upper()}-OK", {"class": "StockBucket", "can_issue_to_v3": avail_q > 0, "blocks_aosr": False, "missing_docs": []}),
                    ("quarantine", quar_q, f"V2-{cat.upper()}-QC", {"class": "StockBucket", "can_issue_to_v3": False, "blocks_aosr": quar_q > 0, "missing_docs": gate["missing"]}),
                    ("shortage", short_q, "V2-WAIT-TTN", {"class": "StockBucket", "can_issue_to_v3": False, "blocks_aosr": short_q > 0, "claim_ready": short_q > 0, "missing_docs": []}),
                ]
                for btype, qty, cell, attrs in specs:
                    bid = f"bkt:{int(doc_id)}:{int(node_id)}:{btype}"
                    cur.execute(
                        """
                        INSERT INTO bp_stock_buckets
                            (bucket_id, doc_id, node_id, category, bucket_type, qty, unit, batch_no, warehouse_cell, valid_until, can_issue_to_v3, blocks_aosr, missing_docs, updated_at)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                        """,
                        [bid, int(doc_id), int(node_id), cat, btype, qty, unit or "", batch_no, cell, valid_until, int(attrs["can_issue_to_v3"]), int(attrs["blocks_aosr"]), miss_str if btype == "quarantine" else "", now],
                    )
                    objects.append(
                        StockBucket(
                            id=bid,
                            doc_id=int(doc_id),
                            node_id=int(node_id),
                            title=title,
                            category=cat,
                            bucket_type=btype,
                            qty=qty,
                            unit=unit or "",
                            batch_no=batch_no,
                            warehouse_cell=cell,
                            valid_until=valid_until,
                            attributes=attrs,
                        )
                    )

    totals = {bt: round(sum(o.qty for o in objects if o.bucket_type == bt), 3) for bt in BUCKET_TYPES}
    return {"ok": True, "doc_id": int(doc_id), "model": "StockBucket", "totals": totals, "count": len(objects), "buckets": [asdict(o) for o in objects]}
