import re

WALL_PIE_CATALOG = {
    "1": {
        "code": "\u0422\u0438\u043f 1 (1.1 - 1.6)",
        "base": "\u041c\u043e\u043d\u043e\u043b\u0438\u0442 (\u0436/\u0431 \u0441\u0442\u0435\u043d\u0430)",
        "gost": "\u0421\u041f 63.13330 / \u0421\u041f 71.13330",
        "layers": [
            {"name": "\u0416/\u0431 \u043c\u043e\u043d\u043e\u043b\u0438\u0442 200 \u043c\u043c", "norm": 0.20, "unit": "\u043c3"},
            {"name": "\u0413\u0440\u0443\u043d\u0442\u043e\u0432\u043a\u0430 \u0431\u0435\u0442\u043e\u043d\u043e\u043a\u043e\u043d\u0442\u0430\u043a\u0442", "norm": 0.35, "unit": "\u043a\u0433"},
            {"name": "\u0428\u0442\u0443\u043a\u0430\u0442\u0443\u0440\u043a\u0430 \u0446\u0435\u043c\u0435\u043d\u0442\u043d\u0430\u044f 15 \u043c\u043c", "norm": 21.0, "unit": "\u043a\u0433"},
            {"name": "\u0428\u043f\u0430\u0442\u043b\u0451\u0432\u043a\u0430 + \u043e\u043a\u0440\u0430\u0441\u043a\u0430 2 \u0441\u043b\u043e\u044f", "norm": 1.6, "unit": "\u043a\u0433"},
        ],
    },
    "2": {
        "code": "\u0422\u0438\u043f 2 (2.1 - 2.6)",
        "base": "\u041f\u0413\u041f (\u043f\u0430\u0437\u043e\u0433\u0440\u0435\u0431\u043d\u0435\u0432\u044b\u0435 \u043f\u043b\u0438\u0442\u044b)",
        "gost": "\u0413\u041e\u0421\u0422 6428-2018",
        "layers": [
            {"name": "\u041f\u0413\u041f 80/100 \u043c\u043c \u043d\u0430 \u043a\u043b\u0435\u0439", "norm": 3.0, "unit": "\u0448\u0442."},
            {"name": "\u041a\u043b\u0435\u0439 \u043c\u043e\u043d\u0442\u0430\u0436\u043d\u044b\u0439 \u0433\u0438\u043f\u0441\u043e\u0432\u044b\u0439", "norm": 2.2, "unit": "\u043a\u0433"},
            {"name": "\u0428\u043f\u0430\u0442\u043b\u0451\u0432\u043a\u0430 \u0433\u0438\u043f\u0441\u043e\u0432\u0430\u044f 3 \u043c\u043c", "norm": 3.0, "unit": "\u043a\u0433"},
            {"name": "\u0424\u0438\u043d\u0438\u0448\u043d\u0430\u044f \u043e\u043a\u0440\u0430\u0441\u043a\u0430 / \u043f\u043b\u0438\u0442\u043a\u0430", "norm": 0.45, "unit": "\u043a\u0433"},
        ],
    },
    "3": {
        "code": "\u0422\u0438\u043f 3 (3.1 - 3.6)",
        "base": "\u0413\u0430\u0437\u043e\u0431\u043b\u043e\u043a (\u044f\u0447\u0435\u0438\u0441\u0442\u044b\u0439 \u0431\u0435\u0442\u043e\u043d)",
        "gost": "\u0413\u041e\u0421\u0422 31360-2007",
        "layers": [
            {"name": "\u0413\u0430\u0437\u043e\u0431\u0435\u0442\u043e\u043d D500 200 \u043c\u043c", "norm": 0.20, "unit": "\u043c3"},
            {"name": "\u041a\u043b\u0435\u0439 \u0434\u043b\u044f \u044f\u0447\u0435\u0438\u0441\u0442\u043e\u0433\u043e \u0431\u0435\u0442\u043e\u043d\u0430", "norm": 5.0, "unit": "\u043a\u0433"},
            {"name": "\u0428\u0442\u0443\u043a\u0430\u0442\u0443\u0440\u043a\u0430 \u043f\u043e \u0441\u0435\u0442\u043a\u0435 15 \u043c\u043c", "norm": 18.0, "unit": "\u043a\u0433"},
            {"name": "\u0428\u043f\u0430\u0442\u043b\u0451\u0432\u043a\u0430 + \u043e\u043a\u0440\u0430\u0441\u043a\u0430", "norm": 1.5, "unit": "\u043a\u0433"},
        ],
    },
    "4": {
        "code": "\u0422\u0438\u043f 4 (4.1 - 4.5)",
        "base": "\u0417\u0432\u0443\u043a\u043e\u0438\u0437\u043e\u043b\u044f\u0446\u0438\u044f (\u043a\u0430\u0440\u043a\u0430\u0441 + \u043c\u0438\u043d\u0432\u0430\u0442\u0430)",
        "gost": "\u0421\u041f 51.13330",
        "layers": [
            {"name": "\u041f\u0440\u043e\u0444\u0438\u043b\u044c \u041f\u0421/\u041f\u041d \u043d\u0430 \u0432\u0438\u0431\u0440\u043e\u043b\u0435\u043d\u0442\u0435", "norm": 2.8, "unit": "\u043f\u043e\u0433.\u043c"},
            {"name": "\u0410\u043a\u0443\u0441\u0442\u0438\u0447\u0435\u0441\u043a\u0430\u044f \u043c\u0438\u043d\u0432\u0430\u0442\u0430 50 \u043c\u043c", "norm": 1.05, "unit": "\u043c2"},
            {"name": "\u0413\u0412\u041b\u0412 + \u0413\u041a\u041b\u0412 2 \u0441\u043b\u043e\u044f", "norm": 2.1, "unit": "\u043c2"},
        ],
    },
    "5": {
        "code": "\u0422\u0438\u043f 5 (5.1 - 5.6)",
        "base": "\u0413\u041a\u041b (\u043f\u0435\u0440\u0435\u0433\u043e\u0440\u043e\u0434\u043a\u0430 \u043d\u0430 \u043a\u0430\u0440\u043a\u0430\u0441\u0435)",
        "gost": "\u0413\u041e\u0421\u0422 6266-97",
        "layers": [
            {"name": "\u041c\u0435\u0442\u0430\u043b\u043b\u043e\u043a\u0430\u0440\u043a\u0430\u0441 75/100 \u043c\u043c", "norm": 2.6, "unit": "\u043f\u043e\u0433.\u043c"},
            {"name": "\u0417\u0430\u043f\u043e\u043b\u043d\u0435\u043d\u0438\u0435 \u043c\u0438\u043d\u043f\u043b\u0438\u0442\u043e\u0439", "norm": 1.05, "unit": "\u043c2"},
            {"name": "\u041e\u0431\u0448\u0438\u0432\u043a\u0430 \u0413\u041a\u041b/\u0413\u041a\u041b\u0412 2 \u0441\u043b\u043e\u044f", "norm": 2.1, "unit": "\u043c2"},
            {"name": "\u0417\u0430\u0434\u0435\u043b\u043a\u0430 \u0448\u0432\u043e\u0432 + \u0448\u043f\u0430\u0442\u043b\u0451\u0432\u043a\u0430", "norm": 0.8, "unit": "\u043a\u0433"},
        ],
    },
}

def resolve_wall_pie(type_code: str, area_m2: float = 100.0) -> dict:
    m = re.search(r"([1-5])(?:\.(\d+))?", str(type_code or "1"))
    grp = m.group(1) if m else "1"
    info = WALL_PIE_CATALOG.get(grp, WALL_PIE_CATALOG["1"])
    calc_layers = []
    for lr in info["layers"]:
        total = round(lr["norm"] * float(area_m2 or 0), 2)
        calc_layers.append({**lr, "total": total})
    return {
        "type_code": type_code or info["code"],
        "group": grp,
        "code": info["code"],
        "base": info["base"],
        "gost": info["gost"],
        "area_m2": float(area_m2 or 0),
        "layers": calc_layers,
    }
