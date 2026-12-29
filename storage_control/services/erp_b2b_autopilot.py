from storage_control.services.partner_logistics import compare_offers_with_logistics
from collections import defaultdict
from django.db import connection

from storage_control.services.integration_outbox import emit_integration_event
from storage_control.services.quality_gate import attach_quality_doc
from storage_control.services.quote_engine import build_quote
from storage_control.services.stock_ledger import allocate_fefo, get_visible_balance
from storage_control.services.wms_buckets import sync_doc_buckets

def build_b2b_supplier_orders(doc_id: int) -> dict:
    """?????????? ??????? ? ????????? ???? ?? ??????????? ? ?????? B2B-?????? ? bp_outbox."""
    quote = build_quote(int(doc_id), is_staff=True)
    with connection.cursor() as cur:
        cur.execute("SELECT item_group, supplier FROM bp_supplier_prices")
        grp_sup = {str(g).lower(): str(s or "dealer") for g, s in cur.fetchall()}
        cur.execute("SELECT pattern, supplier FROM bp_sku_prices ORDER BY priority ASC")
        sku_sup = [(str(p).lower(), str(s or "dealer_sku")) for p, s in cur.fetchall()]

    by_supplier = defaultdict(lambda: {"lines": 0, "packs": 0, "cost_total": 0.0, "items": []})
    for pos in quote.get("positions", []):
        if float(pos.get("need_qty") or 0) <= 0 or int(pos.get("packs") or 0) <= 0:
            continue
        tlow = str(pos.get("title") or "").lower()
        supplier = grp_sup.get(str(pos.get("group") or "").lower(), "dealer")
        for pat, sup in sku_sup:
            if pat and pat in tlow:
                _ranked = compare_offers_with_logistics(pat, qty=float(pos.get("order_qty") or 1), distance_km=25.0)
                supplier = _ranked[0]["supplier"] if _ranked else sup
                break
        line_cost = round(float(pos.get("order_qty") or 0) * float(pos.get("cost_unit_price") or 0), 2)
        b = by_supplier[supplier]
        b["lines"] += 1
        b["packs"] += int(pos.get("packs") or 0)
        b["cost_total"] = round(b["cost_total"] + line_cost, 2)
        b["items"].append(
            {
                "title": pos["title"],
                "packs": pos["packs"],
                "pack_label": pos["pack_label"],
                "order_qty": pos["order_qty"],
            }
        )

    outbox_keys = {}
    for sup, data in by_supplier.items():
        outbox_keys[sup] = emit_integration_event(
            int(doc_id),
            "supplier_api",
            "b2b_po_draft",
            {"supplier": sup, "lines": data["lines"], "packs": data["packs"], "cost_total": data["cost_total"]},
        )
    return {
        "doc_id": int(doc_id),
        "suppliers_count": len(by_supplier),
        "summary": {
            s: {"lines": d["lines"], "packs": d["packs"], "cost_total": d["cost_total"], "outbox": outbox_keys[s][:8], "items": d["items"]}
            for s, d in by_supplier.items()
        },
    }

def run_b2b_erp_smoke(doc_id: int = 83) -> dict:
    with connection.cursor() as cur:
        cur.execute(
            """
            SELECT id, title, fact_qty
            FROM bp_nodes
            WHERE doc_id = %s AND node_type = 'material' AND fact_qty > 0
            ORDER BY id ASC
            LIMIT 1
            """,
            [int(doc_id)],
        )
        row = cur.fetchone()
    if not row:
        return {"ok": False, "reason": "no_fact_material"}

    nid, title, fact_q = int(row[0]), str(row[1]), float(row[2])
    attach_quality_doc(
        doc_id=int(doc_id),
        node_id=nid,
        doc_kind="passport",
        doc_number="PAS-2026-002",
        covered_qty=fact_q,
        batch_no="B-2026-02",
        valid_until="2027-12-31",
        source="web_manager",
    )
    with connection.cursor() as cur:
        cur.execute(
            "UPDATE bp_quality_docs SET supplier = %s WHERE doc_id = %s AND node_id = %s AND doc_number = 'PAS-2026-002'",
            ["Severstal-B2B", int(doc_id), nid],
        )
    sync_doc_buckets(int(doc_id))
    rsv_q = round(min(4.0, fact_q * 0.4), 2)
    iss_q = round(min(6.0, fact_q * 0.6), 2)
    rsv = allocate_fefo(int(doc_id), nid, "reserve", "foreman", "brigade-1", rsv_q, "RSV-ERP-01", "b2b reserve")
    other = get_visible_balance(int(doc_id), nid, viewer_id="brigade-2")
    iss = allocate_fefo(int(doc_id), nid, "issue_m15", "foreman", "brigade-1", iss_q, "M15-ERP-01", "stage 1")
    po = build_b2b_supplier_orders(int(doc_id))
    return {"ok": True, "node_id": nid, "title": title[:38], "rsv_ok": rsv.get("ok"), "other_free": other["free_qty"], "issue": iss, "b2b_po": po}
