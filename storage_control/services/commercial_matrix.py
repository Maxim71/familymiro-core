import json, os
from storage_control.models import PurchaseRequest, MaterialPriceCatalog, KeyAliasRegistry

REGION_COEFF = {"msk": ("\u041c\u043e\u0441\u043a\u0432\u0430", 1.15), "mo": ("\u041c\u043e\u0441\u043a\u043e\u0432\u0441\u043a\u0430\u044f \u043e\u0431\u043b.", 1.08), "reg": ("\u0420\u0435\u0433\u0438\u043e\u043d\u044b \u0420\u0424", 1.00)}

def _load_work_classes() -> list[dict]:
    p = os.path.join("config", "fm_ontology.json")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as f:
            return json.load(f).get("work_classes", [])
    return []


LANG_DICT = {
    "zh": {
        "WC-01": "\u571f\u5efa\u4e0e\u6df7\u51dd\u571f\u5de5\u7a0b (\u7ed3\u6784)",
        "WC-02": "\u780c\u4f53\u4e0e\u5899\u4f53\u88c5\u9970\u5de5\u7a0b (\u5efa\u7b51)",
        "WC-03": "\u9632\u706b\u95e8\u7a97\u4e0e\u5b89\u5168\u9632\u62a4 (EI60)",
        "WC-04A": "\u7535\u6c14\u5de5\u7a0b: \u914d\u7535\u67dc\u4e0eUPS\u7535\u6e90",
        "WC-04B": "\u7535\u6c14\u5de5\u7a0b: \u65ad\u8def\u5668\u3001\u63a5\u89e6\u5668\u4e0e\u7167\u660e",
        "WC-04C": "\u7535\u6c14\u5de5\u7a0b: \u7535\u7f06\u7ebf\u8def\u4e0e\u6bcd\u7ebf",
        "WC-05": "\u5ba4\u5916\u7ba1\u7f51\u4e0ePE100\u7ba1\u9053\u5de5\u7a0b",
        "unit_pcs": "\u53f0/\u4ef6", "unit_m2": "\u5e73\u65b9\u7c73",
    },
    "ko": {
        "WC-01": "\ud1a0\ubaa9 \ubc0f \ucca8\uadfc\ucf58\ud06c\ub9ac\ud2b8 \uacf5\uc0ac",
        "WC-02": "\uc870\uc801 \ubc0f \ubcbd\uccb4 \ub9c8\uac10 \uacf5\uc0ac",
        "WC-03": "\ubc29\ud654\ubb38 \ubc0f \ucc3d\ud638 \uc124\uce58 (EI60)",
        "WC-04A": "\uc804\uae30\uc124\ube44: \ubd84\uc804\ubc18 \ubc0f UPS \uc804\uc6d0\uc7a5\uce58",
        "WC-04B": "\uc804\uae30\uc124\ube44: \ucc28\ub2e8\uae30, \uc811\ucd09\uae30 \ubc0f \uc870\uba85",
        "WC-04C": "\uc804\uae30\uc124\ube44: \ucf00\uc774\ube14 \ubc30\uc120 \ubc0f \ubd80\uc2a4\ub355\ud2b8",
        "WC-05": "\uc678\ubd80 \ubc30\uad00 \ubc0f PE100 \uad00\ub85c \uacf5\uc0ac",
        "unit_pcs": "\uac1c/\ub300", "unit_m2": "\u33a1",
    }
}

def build_commercial_matrix(doc, lang: str = "ru", region: str = "msk", margin_pct: float = 18.0) -> list[dict]:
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
            "work_class": f"[{wc['code']}] {LANG_DICT.get(lang, {}).get(wc['code'], wc['class_name'])}", "work_type": wc["work_name"],
            "brigade_norm": wc["brigade"], "region": reg_name, "price_source": price_src,
            "buy_price": buy_price, "conjuncture_quotes": [d1, d2, d3],
            "kp_unit_price": kp_unit_price, "kp_total": round(kp_unit_price * qty, 2),
        })
    return rows
