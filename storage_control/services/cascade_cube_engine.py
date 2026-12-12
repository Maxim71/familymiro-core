import re

YAML_RULES_SPEC = """ontology: familymiro-fm-v2
cascade:
  - stage: 1_coarse_type
  - stage: 2_feature_vector
  - stage: 3_reranker
rules:
  - alias: ["\u0414-", "\u0414\u0422-", "\u0414\u0443\u0441", "\u0414\u041f\u0421", "\u0434\u0432\u0435\u0440\u044c"]
    category: "doors_windows"
    coarse_type: "\u0417\u0430\u043f\u043e\u043b\u043d\u0435\u043d\u0438\u0435 \u043f\u0440\u043e\u0451\u043c\u043e\u0432"
  - alias: ["\u041f\u0420-", "\u041f\u0411", "\u043f\u0435\u0440\u0435\u043c\u044b\u0447\u043a\u0430", "\u0433\u0430\u0437\u043e\u0431\u0435\u0442\u043e\u043d", "\u041f\u0413\u041f"]
    category: "masonry_walls"
    coarse_type: "\u041a\u043b\u0430\u0434\u043a\u0430 \u0438 \u043f\u0435\u0440\u0435\u0433\u043e\u0440\u043e\u0434\u043a\u0438"
  - alias: ["\u0413\u0421", "\u0433\u0438\u043b\u044c\u0437\u0430", "\u0443\u0433\u043e\u043b\u043e\u043a", "\u043f\u043e\u043b\u043e\u0441\u0430"]
    category: "structural_metal"
    coarse_type: "\u041a\u043e\u043d\u0441\u0442\u0440\u0443\u043a\u0442\u0438\u0432 \u0438 \u043c\u0435\u0442\u0430\u043b\u043b"
  - alias: ["\u0422\u0438\u043f 1", "\u0422\u0438\u043f 2", "\u0422\u0438\u043f 3", "\u0422\u0438\u043f 4", "\u0422\u0438\u043f 5", "\u0448\u0442\u0443\u043a\u0430\u0442\u0443\u0440"]
    category: "wall_pies_finishing"
    coarse_type: "\u041f\u0438\u0440\u043e\u0433\u0438 \u0441\u0442\u0435\u043d \u0438 \u043e\u0442\u0434\u0435\u043b\u043a\u0430"
"""

ALIAS_RULES = [
    (("\u0434-", "\u0434\u0442-", "\u0434\u0443\u0441", "\u0434\u043f\u0441", "\u0434\u0432\u0435\u0440"), "doors_windows", "\u0417\u0430\u043f\u043e\u043b\u043d\u0435\u043d\u0438\u0435 \u043f\u0440\u043e\u0451\u043c\u043e\u0432", "GOST_57327"),
    (("\u043f\u0440-", "\u043f\u0431", "\u043f\u0435\u0440\u0435\u043c\u044b\u0447", "\u0433\u0430\u0437\u043e\u0431\u0435\u0442\u043e\u043d", "\u043f\u0433\u043f"), "masonry_walls", "\u041a\u043b\u0430\u0434\u043a\u0430 \u0438 \u043f\u0435\u0440\u0435\u0433\u043e\u0440\u043e\u0434\u043a\u0438", "GOST_948"),
    (("\u0433\u0441", "\u0433\u0438\u043b\u044c\u0437", "\u0443\u0433\u043e\u043b\u043e\u043a", "\u043f\u043e\u043b\u043e\u0441\u0430"), "structural_metal", "\u041a\u043e\u043d\u0441\u0442\u0440\u0443\u043a\u0442\u0438\u0432 \u0438 \u043c\u0435\u0442\u0430\u043b\u043b", "GOST_8509"),
    (("\u0442\u0438\u043f 1", "\u0442\u0438\u043f 2", "\u0442\u0438\u043f 3", "\u0442\u0438\u043f 4", "\u0442\u0438\u043f 5", "\u0448\u0442\u0443\u043a\u0430\u0442\u0443\u0440"), "wall_pies_finishing", "\u041f\u0438\u0440\u043e\u0433\u0438 \u0441\u0442\u0435\u043d \u0438 \u043e\u0442\u0434\u0435\u043b\u043a\u0430", "SP_71_13330"),
]

CUBE_FACES = {
    "face1": {"title": "\u0413\u0440\u0430\u043d\u044c 1: \u0421\u0432\u044f\u0437\u0438 \u043e\u0431\u044a\u0435\u043a\u0442\u043e\u0432", "attrs": ["fm:relations", "fm:openingLink", "fm:wallTypeRef"], "desc": "\u0421\u0432\u044f\u0437\u044b\u0432\u0430\u0435\u0442 \u043f\u0440\u043e\u0451\u043c, \u043f\u0435\u0440\u0435\u043c\u044b\u0447\u043a\u0443, \u0434\u0432\u0435\u0440\u044c \u0438 \u0442\u0438\u043f \u043f\u0438\u0440\u043e\u0433\u0430 \u0441\u0442\u0435\u043d\u044b."},
    "face2": {"title": "\u0413\u0440\u0430\u043d\u044c 2: \u0421\u043f\u0440\u0430\u0432\u043e\u0447\u043d\u0438\u043a \u0413\u041e\u0421\u0422/\u0421\u041f", "attrs": ["fm:gostRef", "fm:fireRatingEI", "fm:pieLayers"], "desc": "\u041f\u0440\u043e\u0432\u0435\u0440\u044f\u0435\u0442 \u0441\u043e\u043e\u0442\u0432\u0435\u0442\u0441\u0442\u0432\u0438\u0435 \u043c\u0430\u0440\u043a\u0438 \u0441\u043f\u0440\u0430\u0432\u043e\u0447\u043d\u0438\u043a\u0443 \u0413\u041e\u0421\u0422 \u0438 \u043f\u0438\u0440\u043e\u0433\u0430\u043c 1-5."},
    "face3": {"title": "\u0413\u0440\u0430\u043d\u044c 3: \u0423\u043a\u043b\u0430\u0434\u043a\u0430 \u0444\u0430\u043a\u0442\u0430", "attrs": ["fm:planQty", "fm:factQty", "fm:layingCheck"], "desc": "\u0421\u0432\u0435\u0440\u044f\u0435\u0442 \u0444\u0430\u043a\u0442\u0438\u0447\u0435\u0441\u043a\u0443\u044e \u0443\u043a\u043b\u0430\u0434\u043a\u0443 \u0438 \u043f\u0440\u0438\u0451\u043c\u043a\u0443 \u0441 \u043f\u0440\u043e\u0435\u043a\u0442\u043e\u043c."},
    "face4": {"title": "\u0413\u0440\u0430\u043d\u044c 4: YAML Alias->Rule->Category", "attrs": ["fm:alias", "fm:ruleId", "fm:multilabelTags"], "desc": "\u041f\u043e\u0434\u0430\u0451\u0442 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438, \u0441\u0442\u043e\u0438\u043c\u043e\u0441\u0442\u044c, \u0434\u0435\u0434\u043b\u0430\u0439\u043d\u044b \u0438 \u0432\u0435\u043a\u0442\u043e\u0440."},
}

def cascade_classify_and_rerank(text: str, candidates: list[dict] | None = None) -> dict:
    low = (text or "").lower()
    matched_cats, coarse, rule_id = [], "\u041e\u0431\u0449\u0435\u0441\u0442\u0440\u043e\u0439", "DEFAULT_RULE"
    for aliases, cat, coarse_title, r_id in ALIAS_RULES:
        if any(a in low for a in aliases):
            matched_cats.append(cat)
            if len(matched_cats) == 1:
                coarse, rule_id = coarse_title, r_id
    if not matched_cats:
        matched_cats = ["general_construction"]
    vec = {
        "has_fire_ei": 1.0 if "ei" in low else 0.0,
        "has_gost": 1.0 if "\u0433\u043e\u0441\u0442" in low else 0.0,
        "has_dims": 1.0 if re.search(r"\d{3,4}\s*[x\u0445]\s*\d{3,4}", low) else 0.0,
        "has_pie_type": 1.0 if "\u0442\u0438\u043f" in low else 0.0,
    }
    tokens = set(re.findall(r"[\w-]+", low))
    ranked = []
    for c in (candidates or []):
        c_low = (c.get("name") or "").lower()
        c_toks = set(re.findall(r"[\w-]+", c_low))
        overlap = len(tokens & c_toks) / max(len(tokens | c_toks), 1)
        cat_bonus = 0.35 if any(k in c_low for k in matched_cats) else 0.0
        score = round(overlap + cat_bonus + 0.1 * sum(vec.values()), 4)
        ranked.append({**c, "rerank_score": score})
    ranked.sort(key=lambda x: x["rerank_score"], reverse=True)
    return {
        "coarse_type": coarse,
        "rule": rule_id,
        "multilabel_categories": matched_cats,
        "feature_vector": vec,
        "reranked": ranked,
    }
