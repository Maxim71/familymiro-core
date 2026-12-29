import hashlib
import json
import re
from datetime import datetime, timezone

from django.db import connection, transaction
from storage_control.services.brain_schema import _enable_fk, ensure_brain_schema


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _slug_key(title: str) -> str:
    norm = " ".join(re.sub(r"[^0-9a-z\u0430-\u044f\u0451-]+", " ", (title or "").lower()).split())
    digest = hashlib.sha1(norm.encode("utf-8")).hexdigest()[:10]
    return f"seo:{digest}"


def build_seo_and_forecast(doc_id: int) -> dict:
    """?????? SEO-???????? (FEEDS_SEO) ? ??????? ????????/?????? ???????? ?? bp_nodes ? bp_domain_events."""
    ensure_brain_schema()
    now = _now()
    with transaction.atomic():
        with connection.cursor() as cur:
            _enable_fk(cur)
            cur.execute(
                """
                SELECT id, title, unit, plan_qty, fact_qty, confidence
                FROM bp_nodes
                WHERE doc_id = %s AND node_type = 'material'
                """,
                [int(doc_id)],
            )
            materials = cur.fetchall()
            if not materials:
                return {"doc_id": int(doc_id), "clusters": 0, "items": []}

            cur.execute(
                """
                SELECT node_id, COUNT(*)
                FROM bp_domain_events
                WHERE doc_id = %s AND node_id IS NOT NULL
                GROUP BY node_id
                """,
                [int(doc_id)],
            )
            event_counts = dict(cur.fetchall())

            grouped = {}
            for node_id, title, unit, plan_q, fact_q, conf in materials:
                ckey = _slug_key(title)
                bucket = grouped.setdefault(
                    ckey,
                    {
                        "title": title.strip(),
                        "unit": unit or "",
                        "plan_qty": 0.0,
                        "fact_qty": 0.0,
                        "events": 0,
                        "confidence": float(conf or 0.5),
                        "node_ids": [],
                    },
                )
                bucket["plan_qty"] += float(plan_q or 0.0)
                bucket["fact_qty"] += float(fact_q or 0.0)
                bucket["events"] += int(event_counts.get(node_id, 0))
                bucket["node_ids"].append(node_id)

            forecast_items = []
            for ckey, b in grouped.items():
                deficit = max(0.0, b["plan_qty"] - b["fact_qty"])
                signal = round(min(1.0, 0.35 + 0.4 * b["confidence"] + 0.05 * b["events"]), 2)
                payload = json.dumps(
                    {
                        "schema_type": "Product",
                        "deficit_qty": deficit,
                        "demand_signal": signal,
                        "events_count": b["events"],
                    },
                    ensure_ascii=False,
                )
                cur.execute(
                    """
                    INSERT INTO bp_nodes
                        (doc_id, canonical_key, node_type, title, unit, plan_qty, fact_qty, visibility, confidence, payload_json, updated_at)
                    VALUES (%s, %s, 'seo_cluster', %s, %s, %s, %s, 'public_seo', %s, %s, %s)
                    ON CONFLICT (doc_id, canonical_key) DO UPDATE SET
                        title = excluded.title,
                        unit = excluded.unit,
                        plan_qty = excluded.plan_qty,
                        fact_qty = excluded.fact_qty,
                        confidence = excluded.confidence,
                        payload_json = excluded.payload_json,
                        updated_at = excluded.updated_at
                    """,
                    [int(doc_id), ckey, b["title"], b["unit"], b["plan_qty"], b["fact_qty"], signal, payload, now],
                )
                cur.execute(
                    "SELECT id FROM bp_nodes WHERE doc_id = %s AND canonical_key = %s",
                    [int(doc_id), ckey],
                )
                seo_id = cur.fetchone()[0]
                for src_id in b["node_ids"]:
                    cur.execute(
                        """
                        INSERT INTO bp_synapses (doc_id, src_node_id, dst_node_id, relation, weight, updated_at)
                        VALUES (%s, %s, %s, 'FEEDS_SEO', %s, %s)
                        ON CONFLICT (src_node_id, dst_node_id, relation) DO UPDATE SET
                            weight = excluded.weight,
                            updated_at = excluded.updated_at
                        """,
                        [int(doc_id), src_id, seo_id, signal, now],
                    )
                forecast_items.append(
                    {
                        "canonical_key": ckey,
                        "title": b["title"],
                        "unit": b["unit"],
                        "plan_qty": b["plan_qty"],
                        "deficit_qty": deficit,
                        "demand_signal": signal,
                    }
                )

    forecast_items.sort(key=lambda x: (x["demand_signal"], x["deficit_qty"]), reverse=True)
    bundles_linked = _attach_bundles(int(doc_id))
    return {"doc_id": int(doc_id), "clusters": len(forecast_items), "bundles": bundles_linked, "items": forecast_items[:25]}


def _attach_bundles(doc_id: int) -> int:
    ensure_brain_schema()
    now = _now()
    linked = 0
    with transaction.atomic():
        with connection.cursor() as cur:
            _enable_fk(cur)
            cur.execute(
                """
                SELECT category, relation, visibility, weight, match_tokens, bundle_title
                FROM bp_behavior_rules
                WHERE active = 1
                ORDER BY priority ASC
                """
            )
            rules = [
                (
                    cat,
                    rel,
                    vis,
                    float(w),
                    [t.strip().lower() for t in (toks or "").split(",") if t.strip()],
                    btitle,
                )
                for cat, rel, vis, w, toks, btitle in cur.fetchall()
            ]
            cur.execute(
                "SELECT id, title, plan_qty FROM bp_nodes WHERE doc_id = %s AND node_type = 'material'",
                [int(doc_id)],
            )
            for mat_id, title, plan_q in cur.fetchall():
                low = (title or "").lower()
                for cat, rel, vis, w, tokens, btitle in rules:
                    if any(re.search(r"(?<![0-9a-z\u0430-\u044f\u0451])" + re.escape(tok), low) for tok in tokens):
                        bkey = f"bundle:{cat}:{mat_id}"
                        cur.execute(
                            """
                            INSERT INTO bp_nodes
                                (doc_id, canonical_key, node_type, title, unit, plan_qty, fact_qty, visibility, confidence, updated_at)
                            VALUES (%s, %s, 'bundle', %s, 'set', %s, 0, %s, %s, %s)
                            ON CONFLICT (doc_id, canonical_key) DO UPDATE SET
                                title = excluded.title,
                                plan_qty = excluded.plan_qty,
                                visibility = excluded.visibility,
                                confidence = excluded.confidence,
                                updated_at = excluded.updated_at
                            """,
                            [int(doc_id), bkey, btitle, float(plan_q or 1.0), vis, w, now],
                        )
                        cur.execute(
                            "SELECT id FROM bp_nodes WHERE doc_id = %s AND canonical_key = %s",
                            [int(doc_id), bkey],
                        )
                        bundle_id = cur.fetchone()[0]
                        cur.execute(
                            """
                            INSERT INTO bp_synapses (doc_id, src_node_id, dst_node_id, relation, weight, updated_at)
                            VALUES (%s, %s, %s, %s, %s, %s)
                            ON CONFLICT (src_node_id, dst_node_id, relation) DO UPDATE SET
                                weight = excluded.weight,
                                updated_at = excluded.updated_at
                            """,
                            [int(doc_id), mat_id, bundle_id, rel, w, now],
                        )
                        linked += 1
                        break
    return linked
