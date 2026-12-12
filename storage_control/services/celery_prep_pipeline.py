import math
import re
from collections import Counter
from storage_control.services.engineering_ontology import classify_engineering_line

try:
    from celery import shared_task
except Exception:
    def shared_task(fn=None, **kw):
        return fn if fn else (lambda f: f)

def _tokenize(text: str) -> list[str]:
    return re.findall(r"[\u0430-\u044f\u0451a-z0-9-]+", (text or "").lower())

def _e5_hash_embedding(text: str, dim: int = 32) -> list[float]:
    vec = [0.0] * dim
    for tok in _tokenize("passage: " + (text or "")):
        idx = abs(hash(tok)) % dim
        vec[idx] += 1.0
    norm = math.sqrt(sum(v * v for v in vec)) or 1.0
    return [v / norm for v in vec]

def hybrid_e5_tfidf_search(query: str, corpus: list[dict], top_k: int = 3) -> list[dict]:
    if not corpus:
        return []
    q_toks = _tokenize(query)
    q_cnt = Counter(q_toks)
    q_vec = _e5_hash_embedding(query)
    doc_toks = [_tokenize(c.get("name", "")) for c in corpus]
    n_docs = len(corpus)
    df = Counter()
    for toks in doc_toks:
        for t in set(toks):
            df[t] += 1
    scored = []
    for idx, item in enumerate(corpus):
        toks = doc_toks[idx]
        t_cnt = Counter(toks)
        tfidf = sum(q_cnt[t] * t_cnt[t] * math.log((n_docs + 1) / (df[t] + 1) + 1.0) for t in q_cnt)
        tfidf_norm = min(tfidf / max(len(q_toks) * 2.5, 1.0), 1.0)
        d_vec = _e5_hash_embedding(item.get("name", ""))
        e5_cos = sum(a * b for a, b in zip(q_vec, d_vec))
        hybrid = round(0.55 * tfidf_norm + 0.45 * max(e5_cos, 0.0), 4)
        scored.append({**item, "tfidf_score": round(tfidf_norm, 4), "e5_score": round(e5_cos, 4), "hybrid_score": hybrid})
    scored.sort(key=lambda x: x["hybrid_score"], reverse=True)
    return scored[:top_k]

@shared_task(name="prep.step1_extract_sources")
def step1_extract_sources(source_type: str, raw_payload: str) -> dict:
    lines = [ln.strip() for ln in (raw_payload or "").splitlines() if ln.strip()]
    return {"step": "1_extract", "source_type": source_type.upper(), "raw_lines": lines, "count": len(lines)}

@shared_task(name="prep.step2_ontology_normalize")
def step2_ontology_normalize(step1_out: dict) -> dict:
    items = []
    for ln in step1_out.get("raw_lines", []):
        parsed = classify_engineering_line(ln) or {"mark": "", "name": ln, "qty": 1.0, "unit": "\u0448\u0442.", "discipline": "general", "discipline_title": "\u041e\u0431\u0449\u0435\u0441\u0442\u0440\u043e\u0439", "stage": 2}
        if parsed:
            items.append(parsed)
    return {"step": "2_ontology", "items": items, "count": len(items)}

@shared_task(name="prep.step3_hybrid_e5_tfidf_and_llm_route")
def step3_hybrid_e5_tfidf_and_llm_route(step2_out: dict, catalog: list[dict] | None = None) -> dict:
    enriched = []
    for it in step2_out.get("items", []):
        hits = hybrid_e5_tfidf_search(it["name"], catalog or [], top_k=1)
        best = hits[0] if hits else None
        conf = best["hybrid_score"] if best else 0.0
        route = "FAST_LOCAL_ONTOLOGY" if (conf >= 0.55 or it.get("mark")) else "EXPENSIVE_LLM_ESCALATION"
        enriched.append({**it, "best_match": best, "confidence": conf, "llm_route": route})
    return {"step": "3_e5_tfidf_llm_router", "enriched": enriched}

def run_independent_prep_pipeline(source_type: str, raw_payload: str, catalog: list[dict] | None = None) -> dict:
    s1 = (step1_extract_sources.run if hasattr(step1_extract_sources, "run") else step1_extract_sources)(source_type, raw_payload)
    s2 = (step2_ontology_normalize.run if hasattr(step2_ontology_normalize, "run") else step2_ontology_normalize)(s1)
    s3 = (step3_hybrid_e5_tfidf_and_llm_route.run if hasattr(step3_hybrid_e5_tfidf_and_llm_route, "run") else step3_hybrid_e5_tfidf_and_llm_route)(s2, catalog=catalog)
    return {"pipeline": "celery-dag-v1", "steps": [s1["step"], s2["step"], s3["step"]], "result": s3["enriched"]}
