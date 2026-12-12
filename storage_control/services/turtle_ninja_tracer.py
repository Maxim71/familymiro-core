import re

POOL_COLORS = {
    "revision_red": {"color": "#ef4444", "label": "\u041a\u0440\u0430\u0441\u043d\u044b\u0439: \u041e\u0431\u043b\u0430\u043a\u043e \u0440\u0435\u0432\u0438\u0437\u0438\u0438 (\u0418\u0437\u043c.)"},
    "node_blue": {"color": "#0ea5e9", "label": "\u0421\u0438\u043d\u0438\u0439: \u0423\u0437\u0435\u043b \u041c 1:20 / \u041f\u0440\u0438\u043c\u044b\u043a\u0430\u043d\u0438\u0435"},
    "delta_amber": {"color": "#f59e0b", "label": "\u042f\u043d\u0442\u0430\u0440\u043d\u044b\u0439: \u041e\u0442\u043a\u043b\u043e\u043d\u0435\u043d\u0438\u0435 / \u0414\u0435\u0444\u0438\u0446\u0438\u0442 (+Delta)"},
    "approved_emerald": {"color": "#10b981", "label": "\u0418\u0437\u0443\u043c\u0440\u0443\u0434\u043d\u044b\u0439: \u0423\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u043e \u0413\u041e\u0421\u0422"},
}

def trace_turtle_ninja_pools(items: list) -> list[dict]:
    pools = []
    for it in items:
        nm = it.material_name or ""
        if getattr(it, "revision", "v1.0") != "v1.0" or re.search(r"\b\u0414\u0422-\d+|\u0438\u0437\u043c\.", nm, re.I):
            key = "revision_red"
        elif getattr(it, "fact_qty", None) is not None and getattr(it, "delta_qty", 0) != 0:
            key = "delta_amber"
        elif any(k in nm.lower() for k in ("ytong", "\u0443\u0437\u0435\u043b", "l50", "l 50", "\u0443\u0433\u043e\u043b\u043e\u043a", "\u043f\u0435\u0440\u0435\u0433\u043e\u0440\u043e\u0434")):
            key = "node_blue"
        else:
            key = "approved_emerald"
        meta = POOL_COLORS[key]
        pools.append({"item_id": it.id, "name": nm, "pool_type": key, "color": meta["color"], "badge": meta["label"]})
    return pools
