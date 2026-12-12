import json, os
from storage_control.models import PurchaseRequest, MaterialPriceCatalog, KeyAliasRegistry

REGION_COEFF = {"msk": ("\u041c\u043e\u0441\u043a\u0432\u0430", 1.15), "mo": ("\u041c\u043e\u0441\u043a\u043e\u0432\u0441\u043a\u0430\u044f \u043e\u0431\u043b.", 1.08), "reg": ("\u0420\u0435\u0433\u0438\u043e\u043d\u044b \u0420\u0424", 1.00)}

def _load_work_classes() -> list[dict]:
    p = os.path.join("config", "fm_ontology.json")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            return json.load(f).get("work_classes", [])
    return []

def build_commercial_matrix(doc, region: str = "msk", margin_pct: float = 18.0) -> list[dict]:
    items = list(PurchaseRequest.objects.filter(document=doc).order_by("id")) if doc else []
    if not items:
        items = list(PurchaseRequest.objects.order_by("-id")[:50])
    catalog = list(MaterialPriceCatalog.objects.all())
    aliases = list(KeyAliasRegistry.objects.all())
    w_classes = _load_work_classes()
    reg_name, reg_k = REGION_COEFF.get(region, REGION_COEFF["msk"])
    rows = []
    for it in items[:50]:
        low = (it.material_name or "").lower()
        # Expand canonical meaning via KeyAliasRegistry if matched
        canonical_hint = ""
        for al in aliases:
            a_key = (getattr(al, "alias", "") or getattr(al, "key", "") or "").lower()
            if a_key and len(a_key) >= 2 and a_key in low:
                canonical_hint = (getattr(al, "canonical", "") or getattr(al, "canonical_name", "") or "").lower()
                break
        search_blob = f"{low} {canonical_hint}"
        wc = next((w for w in w_classes if any(k in search_blob for k in w.get("keywords", []))), {
            "code": "WC-02", "class_name": "\u041e\u0431\u0449\u0435\u0441\u0442\u0440\u043e\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0435 \u0440\u0430\u0431\u043e\u0442\u044b",
            "work_name": "\u041c\u043e\u043d\u0442\u0430\u0436 \u043f\u043e \u043f\u0440\u043e\u0435\u043a\u0442\u0443", "brigade": "\u0417\u0432\u0435\u043d\u043e 2 \u0447\u0435\u043b.", "work_rate": 1650.0, "default_mat": 1250.0
        })
        cat_hit = next((c for c in catalog if any(w in (getattr(c, "name", "") or getattr(c, "material_name", "") or "").lower() for w in search_blob.split() if len(w) > 3)), None)
        cat_price = float(getattr(cat_hit, "price", 0) or getattr(cat_hit, "unit_price", 0) or 0)
        if cat_price > 0:
            base_mat, price_src = cat_price, "\u041f\u0440\u0430\u0439\u0441 \u0411\u0414"
        else:
            base_mat, price_src = float(wc.get("default_mat", 1250.0)), "\u041d\u043e\u0440\u043c\u0430\u0442\u0438\u0432 \u0413\u042d\u0421\u041d"
        d1, d2, d3 = round(base_mat * reg_k, 2), round(base_mat * reg_k * 1.06, 2), round(base_mat * reg_k * 1.12, 2)
        buy_price = min(d1, d2, d3)
        kp_unit_price = round((buy_price + round(float(wc.get("work_rate", 1500.0)) * reg_k, 2)) * (1 + margin_pct / 100.0), 2)
        qty = float(it.required_qty or 0)
        rows.append({
            "id": it.id, "material": it.material_name, "qty": qty, "unit": it.unit or "\u0448\u0442.",
            "work_class": f"[{wc['code']}] {wc['class_name']}", "work_type": wc["work_name"],
            "brigade_norm": wc["brigade"], "region": reg_name, "price_source": price_src,
            "buy_price": buy_price, "conjuncture_quotes": [d1, d2, d3],
            "kp_unit_price": kp_unit_price, "kp_total": round(kp_unit_price * qty, 2),
        })
    return rows
