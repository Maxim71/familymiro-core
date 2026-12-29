def analyze_request(prompt: str, source: str = "web_manager") -> dict:
    low = (prompt or "").lower()
    role_map = {
        "web_client": "client",
        "telegram": "foreman",
        "web_manager": "manager_pto",
        "assistant": "manager_pto",
    }
    role = role_map.get(source, "manager_pto")

    rules = [
        ("paint_calc", ("\u043a\u0440\u0430\u0441\u043a", "\u043e\u043a\u0440\u0430\u0441", "\u044d\u043c\u0430\u043b", "ral", "paint")),
        ("aosr", ("\u0430\u043e\u0441\u0440", "\u043e\u0436\u0440", "\u0430\u043a\u0442", "\u0442\u0435\u0445\u043d\u0430\u0434\u0437\u043e\u0440")),
        ("warehouse", ("\u0441\u043a\u043b\u0430\u0434", "\u0442\u0442\u043d", "\u0434\u0435\u0444\u0438\u0446\u0438\u0442", "\u043f\u0440\u0438\u0451\u043c\u043a", "\u043f\u0440\u0438\u0435\u043c\u043a")),
        ("quote", ("\u043a\u043f", "\u0446\u0435\u043d", "\u0441\u043c\u0435\u0442", "\u0437\u0430\u043a\u0443\u043f", "\u0441\u0442\u043e\u0438\u043c")),
    ]
    intent = "audit"
    for name, tokens in rules:
        if any(t in low for t in tokens):
            intent = name
            break

    missing = []
    if intent == "paint_calc":
        if "ral" not in low:
            missing.append("RAL")
        if "\u0441\u043b\u043e" not in low:
            missing.append("\u0447\u0438\u0441\u043b\u043e \u0441\u043b\u043e\u0451\u0432")
        if not any(t in low for t in ("\u043c2", "\u043c\u00b2", "\u043f\u043b\u043e\u0449\u0430\u0434")):
            missing.append("\u043f\u043b\u043e\u0449\u0430\u0434\u044c (\u043c2)")
    elif intent == "aosr":
        missing.append("\u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u0438\u0435 \u043f\u0440\u0438\u0451\u043c\u043a\u0438 \u0412\u0430\u0433\u043e\u043d\u0430 2")

    return {"role": role, "intent": intent, "missing": missing}

def format_intent_header(prompt: str, source: str = "web_manager") -> str:
    info = analyze_request(prompt, source=source)
    miss = ", ".join(info["missing"]) if info["missing"] else "-"
    return f"[role={info['role']} | intent={info['intent']} | missing={miss}]"
