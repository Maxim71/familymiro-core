MODULES_CATALOG = [
    {"key": "wagon2_intake", "title": "\u0412\u0430\u0433\u043e\u043d 2: \u0421\u043a\u043b\u0430\u0434 + \u0425\u043e\u043b\u043e\u0434\u043d\u044b\u0439 \u0432\u0437\u043e\u0440", "url": "/wagon/2/", "desc": "\u041f\u0440\u0438\u0451\u043c\u043a\u0430 \u0444\u0443\u0440, \u0441\u0445\u0435\u043c\u044b-\u044d\u0442\u0430\u043b\u043e\u043d\u044b \u0438 \u0441\u0442\u043e\u043f-\u0444\u0430\u043a\u0442\u043e\u0440\u044b."},
    {"key": "ttn_reranker", "title": "\u0421\u0432\u0435\u0440\u043a\u0430 \u0422\u0422\u041d \u043f\u043e\u0441\u0442\u0430\u0432\u0449\u0438\u043a\u0430 (Reranker)", "url": "/wagon/2/ttn/", "desc": "\u0410\u0432\u0442\u043e-\u043f\u043e\u0438\u0441\u043a \u043f\u0435\u0440\u0435\u0441\u043e\u0440\u0442\u0430 \u0438 \u043d\u0435\u0434\u043e\u0432\u043e\u0437\u0430."},
    {"key": "wagon3_pies", "title": "\u0412\u0430\u0433\u043e\u043d 3: \u041f\u0438\u0440\u043e\u0433\u0438 \u0441\u0442\u0435\u043d (\u0422\u0438\u043f\u044b 1-5)", "url": "/wagon/3/", "desc": "\u0420\u0430\u0441\u0447\u0451\u0442 \u0441\u043b\u043e\u0451\u0432 \u043d\u0430 \u043c2 \u0438 \u043d\u0430\u0440\u044f\u0434\u044b \u043f\u0440\u043e\u0440\u0430\u0431\u0430."},
    {"key": "wagon9_aosr", "title": "\u0412\u0430\u0433\u043e\u043d 9: \u0410\u041e\u0421\u0420 344/\u043f\u0440 \u0438 \u0422\u0435\u0445\u043dа\u0434зо\u0440", "url": "/wagon/9/aosr/", "desc": "\u0426\u0435\u043f\u043e\u0447\u043a\u0430 \u0444\u0430\u043a\u0442\u043e\u0432 \u0421\u043a\u043b\u0430\u0434 -> \u041f\u043e\u043c\u0435\u0449\u0435\u043d\u0438\u0435 -> \u0410\u041e\u0421\u0420."},
    {"key": "market_seo", "title": "Market Hub: B2B SEO-\u043a\u0430\u0440\u0442\u043e\u0447\u043a\u0438 \u0438 \u0444и\u043b\u044c\u0442\u0440\u044b", "url": "/market-hub/seo/", "desc": "\u041a\u0430\u0442\u0430\u043b\u043e\u0433, \u0444и\u043b\u044c\u0442\u0440\u044b \u0438 \u0440\u0435\u043a\u043e\u043c\u0435\u043d\u0434\u0430\u0446\u0438\u0438."},
]

def predict_tenant_modules(doc_title: str, active_keys: list[str] | None = None) -> list[dict]:
    low = (doc_title or "").lower()
    inferred = {"wagon2_intake"}
    if "\u0430\u0440" in low or "ar" in low:
        inferred.update({"wagon3_pies", "wagon9_aosr"})
    if "\u043a\u0436" in low or "kj" in low:
        inferred.add("wagon9_aosr")
    if "\u0442\u0442\u043d" in low or "ttn" in low:
        inferred.add("ttn_reranker")
    enabled = set(active_keys) if active_keys is not None else inferred
    return [{**m, "enabled": m["key"] in enabled, "predicted": m["key"] in inferred} for m in MODULES_CATALOG]
