import math
from django.db import connection
from storage_control.services.brain_schema import ensure_brain_schema

PACK_RULES = [
    (
        "paint",
        ("\u043a\u0440\u0430\u0441\u043a", "\u044d\u043c\u0430\u043b", "\u0433\u0440\u0443\u043d\u0442", "\u0432\u0434\u0430\u043a", "ral"),
        20.0,
        "\u0432\u0435\u0434\u0440\u043e 20",
    ),
    (
        "dry_mix",
        ("\u0448\u043f\u0430\u0442\u043b", "\u0448\u0442\u0443\u043a\u0430\u0442\u0443\u0440", "\u0446\u0435\u043c\u0435\u043d\u0442", "\u043f\u0435\u0441\u043a\u043e\u0431\u0435\u0442\u043e\u043d", "\u043a\u043b\u0435\u0439"),
        25.0,
        "\u043c\u0435\u0448\u043e\u043a 25",
    ),
    (
        "cable",
        ("\u043a\u0430\u0431\u0435\u043b", "\u043f\u0440\u043e\u0432\u043e\u0434", "utp", "frls", "\u043a\u0441\u0432\u0432"),
        100.0,
        "\u0431\u0443\u0445\u0442\u0430 100",
    ),
    (
        "fastener",
        ("\u0430\u043d\u043a\u0435\u0440", "\u0431\u043e\u043b\u0442", "\u0433\u0430\u0439\u043a", "\u0441\u0430\u043c\u043e\u0440\u0435\u0437", "\u0434\u044e\u0431\u0435\u043b"),
        100.0,
        "\u0443\u043f. 100",
    ),
    (
        "metal",
        ("8509", "103-2006", "\u043f\u0440-", "\u0443\u0433\u043e\u043b", "\u0448\u0432\u0435\u043b\u043b", "\u0430\u0440\u043c\u0430\u0442\u0443\u0440"),
        6.0,
        "\u0445\u043b\u044b\u0441\u0442 6",
    ),
]

def _pick_pack(title: str, unit: str) -> tuple[str, float, str]:
    low = (title or "").lower()
    ulow = (unit or "").lower()
    for code, tokens, size, label in PACK_RULES:
        if any(t in low for t in tokens):
            if code == "metal" and "\u0448\u0442" in ulow:
                return code, 1.0, "\u0448\u0442"
            return code, size, label
    return "general", 1.0, (unit or "\u0435\u0434.")

def build_quote(doc_id: int, is_staff: bool = False) -> dict:
    ensure_brain_schema()
    with connection.cursor() as cur:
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
        cur.execute(
            """
            SELECT b.title, COUNT(*)
            FROM bp_synapses s
            JOIN bp_nodes b ON b.id = s.dst_node_id
            WHERE s.doc_id = %s AND s.relation = 'REQUIRES' AND b.node_type = 'bundle'
            GROUP BY b.title
            ORDER BY b.title ASC
            """,
            [int(doc_id)],
        )
        bundles = [{"title": r[0], "linked_positions": int(r[1])} for r in cur.fetchall()]

    if not materials:
        return {
            "doc_id": int(doc_id),
            "clean": True,
            "mode": "manager_with_margin" if is_staff else "client_clean",
            "positions": [],
            "bundles": [],
            "total_packs": 0,
        }

    with connection.cursor() as _pcur:
        _pcur.execute('SELECT item_group, cost_price, margin_pct FROM bp_supplier_prices')
        price_map = {g: (float(c), float(m)) for g, c, m in _pcur.fetchall()}
        _pcur.execute('SELECT pattern, cost_price, margin_pct FROM bp_sku_prices ORDER BY priority ASC')
        sku_rules = [(str(pat).lower(), float(c), float(m)) for pat, c, m in _pcur.fetchall()]
    items = []
    total_packs = 0
    client_total = 0.0
    cost_total = 0.0
    for mat_id, title, unit, plan_q, fact_q in materials:
        need = max(0.0, float(plan_q or 0.0) - float(fact_q or 0.0))
        base_qty = need if need > 0 else float(plan_q or 0.0)
        group, pack_size, pack_label = _pick_pack(title, unit)
        packs = int(math.ceil(base_qty / pack_size)) if base_qty > 0 else 0
        rounded_qty = round(packs * pack_size, 3)
        total_packs += packs
        row = {
            "node_id": int(mat_id),
            "group": group,
            "title": title,
            "unit": unit,
            "need_qty": round(base_qty, 3),
            "pack_label": pack_label,
            "packs": packs,
            "order_qty": rounded_qty,
        }
        cost_u, margin_p = price_map.get(group, (100.0, 20.0))
        price_source = f'group:{group}'
        _tlow = (title or '').lower()
        for _pat, _sc, _sm in sku_rules:
            if _pat in _tlow:
                cost_u, margin_p = _sc, _sm
                price_source = f'sku:{_pat}'
                break
        client_u = round(cost_u * (1.0 + margin_p / 100.0), 2)
        line_client = round(rounded_qty * client_u, 2)
        line_cost = round(rounded_qty * cost_u, 2)
        client_total += line_client
        cost_total += line_cost
        row["client_unit_price"] = client_u
        row["client_line_total"] = line_client
        row["price_source"] = price_source
        if is_staff:
            row["cost_unit_price"] = cost_u
            row["margin_pct"] = margin_p
            row["overage_qty"] = round(max(0.0, rounded_qty - base_qty), 3)
        items.append(row)

    return {
        "doc_id": int(doc_id),
        "clean": False,
        "mode": "manager_with_margin" if is_staff else "client_clean",
        "positions_count": len(items),
        "total_packs": total_packs,
        "client_total": round(client_total, 2),
        "cost_total": round(cost_total, 2) if is_staff else None,
        "margin_total": round(client_total - cost_total, 2) if is_staff else None,
        "bundles": bundles,
        "positions": items,
    }
