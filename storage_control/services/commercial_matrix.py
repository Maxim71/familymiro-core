from storage_control.models import PurchaseRequest, MaterialPriceCatalog

REGION_COEFF = {"msk": ("\u041c\u043e\u0441\u043a\u0432\u0430", 1.15), "mo": ("\u041c\u043e\u0441\u043a\u043e\u0432\u0441\u043a\u0430\u044f \u043e\u0431\u043b.", 1.08), "reg": ("\u0420\u0435\u0433\u0438\u043e\u043d\u044b \u0420\u0424", 1.00)}

RATE_RULES = [
    (("??", "???", "???", "???", "????"), "\u0421\u0431\u043e\u0440\u043a\u0430 \u0438 \u043c\u043e\u043d\u0442\u0430\u0436 \u0449\u0438\u0442\u0430 (\u042d\u041e\u041c)", "1 \u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043c\u043e\u043d\u0442\u0430\u0436\u043d\u0438\u043a IV \u0440\u0430\u0437\u0440. \u00b7 0.6 \u0447\u0435\u043b.-\u0434\u043d/\u0448\u0442.", 12500.0, 18500.0),
    (("qf", "???", "????", "???????", "????????"), "\u041c\u043e\u043d\u0442\u0430\u0436 \u0438 \u0440\u0430\u0441\u043a\u043b\u044e\u0447\u0435\u043d\u0438\u0435 \u0430\u0432\u0442\u043e\u043c\u0430\u0442\u0430 (\u042d\u041e\u041c)", "1 \u044d\u043b\u0435\u043a\u0442\u0440\u043e\u043c\u043e\u043d\u0442\u0430\u0436\u043d\u0438\u043a \u00b7 0.08 \u0447\u0435\u043b.-\u0434\u043d/\u0448\u0442.", 950.0, 1450.0),
    (("???", "???", "?????", "?????", "?????", "?????"), "\u041f\u0440\u043e\u043a\u043b\u0430\u0434\u043a\u0430 \u043a\u0430\u0431\u0435\u043b\u044c\u043d\u043e\u0439 \u043b\u0438\u043d\u0438\u0438 / \u0442\u0440\u0430\u0441\u0441\u044b (\u042d\u041e\u041c)", "\u0417\u0432\u0435\u043d\u043e 2 \u043c\u043e\u043d\u0442\u0430\u0436\u043d\u0438\u043a\u0430 \u00b7 45 \u043f\u043e\u0433.\u043c/\u0441\u043c\u0435\u043d\u0430", 420.0, 290.0),
    (("????", "?-", "??-", "???"), "\u041c\u043e\u043d\u0442\u0430\u0436 \u0434\u0432\u0435\u0440\u043d\u043e\u0433\u043e \u0431\u043b\u043e\u043a\u0430 EI60 (\u0410\u0420)", "2 \u043c\u043e\u043d\u0442\u0430\u0436\u043d\u0438\u043a\u0430 \u00b7 0.35 \u0447\u0435\u043b.-\u0434\u043d/\u0448\u0442.", 4500.0, 14800.0),
    (("????", "??100", "???", "???"), "\u041f\u0440\u043e\u043a\u043b\u0430\u0434\u043a\u0430 \u0442\u0440\u0443\u0431\u043e\u043f\u0440\u043e\u0432\u043e\u0434\u0430 (\u0412\u041a / \u041d\u0412\u041a)", "\u0417\u0432\u0435\u043d\u043e 2 \u0441\u043b\u0435\u0441\u0430\u0440\u044f \u00b7 30 \u043f\u043e\u0433.\u043c/\u0441\u043c\u0435\u043d\u0430", 890.0, 1150.0),
]

def build_commercial_matrix(doc, region: str = "msk", margin_pct: float = 18.0) -> list[dict]:
    items = list(PurchaseRequest.objects.filter(document=doc).order_by("id")) if doc else []
    if not items:
        items = list(PurchaseRequest.objects.order_by("-id")[:50])
    catalog = list(MaterialPriceCatalog.objects.all())
    reg_name, reg_k = REGION_COEFF.get(region, REGION_COEFF["msk"])
    rows = []
    for it in items[:50]:
        low = (it.material_name or "").lower()
        rule = next((r for r in RATE_RULES if any(k in low for k in r[0])), ((), "\u041c\u043e\u043d\u0442\u0430\u0436 \u0441\u0442\u0440\u043e\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0445 \u043a\u043e\u043d\u0441\u0442\u0440\u0443\u043a\u0446\u0438\u0439", "\u0417\u0432\u0435\u043d\u043e 2 \u0447\u0435\u043b. \u00b7 \u043f\u043e \u043d\u043e\u0440\u043c\u0435 \u0413\u042d\u0421\u041d", 1650.0, 1250.0))
        _, work_name, brigade_norm, base_work, fallback_mat = rule
        cat_hit = next((c for c in catalog if any(w in (getattr(c, "name", "") or getattr(c, "material_name", "") or "").lower() for w in low.split()[:2] if len(w) > 3)), None)
        base_mat = float(getattr(cat_hit, "price", 0) or getattr(cat_hit, "unit_price", 0) or fallback_mat)
        d1, d2, d3 = round(base_mat * reg_k, 2), round(base_mat * reg_k * 1.06, 2), round(base_mat * reg_k * 1.12, 2)
        buy_price = min(d1, d2, d3)
        kp_unit_price = round((buy_price + round(base_work * reg_k, 2)) * (1 + margin_pct / 100.0), 2)
        qty = float(it.required_qty or 0)
        rows.append({
            "id": it.id, "material": it.material_name, "qty": qty, "unit": it.unit or "\u0448\u0442.",
            "work_type": work_name, "brigade_norm": brigade_norm, "region": reg_name,
            "buy_price": buy_price, "conjuncture_quotes": [d1, d2, d3],
            "kp_unit_price": kp_unit_price, "kp_total": round(kp_unit_price * qty, 2),
        })
    return rows
