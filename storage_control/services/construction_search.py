import re
from django.http import JsonResponse

from storage_control.services.unified_sync_snapshot import build_unified_snapshot

_CYR_TO_LAT = str.maketrans("хсркеаомт", "xcpkeaomt")


def normalize_query_tokens(raw: str) -> list[str]:
    text = str(raw or "").lower().replace("ё", "е")
    text = re.sub(r"(\d)\s*[х×]\s*(\d)", r"\1x\2", text)
    text = re.sub(r"[øØdD]\s*(\d+)", r"d\1", text)
    text = re.sub(r"\b[lh]\s*=\s*", " ", text)
    text = re.sub(r"(\d),(\d)", r"\1.\2", text)
    parts = re.findall(r"[a-zа-я0-9.]+", text)
    return [p for p in parts if len(p) >= 2 and p not in ("шт", "кг", "ед")]


def search_construction_items(query: str, client_id: int | None = None) -> dict:
    snap = build_unified_snapshot(client_id)
    q_tokens = normalize_query_tokens(query)
    candidates = []

    for row in snap["kp_rows"]:
        candidates.append({
            "kind": "position",
            "name": row["name"],
            "qty": row["qty"],
            "unit": row["unit"],
            "bucket": row["bucket"],
            "partner_pool": row["partner_pool"],
        })
    for pin in snap["pin_rows"]:
        candidates.append({
            "kind": "pin_ab",
            "name": pin["name"],
            "qty": pin["qty"],
            "unit": pin["unit"],
            "bucket": "pin_ab",
            "partner_pool": pin["domain"],
        })

    if not q_tokens:
        return {"ok": True, "query": query, "client_id": snap["client_id"], "items": candidates}

    scored = []
    for item in candidates:
        hay_raw = f"{item['name']} {item['partner_pool']} {item['bucket']}".lower()
        hay_lat = hay_raw.translate(_CYR_TO_LAT)
        score = 0
        for tok in q_tokens:
            tok_lat = tok.translate(_CYR_TO_LAT)
            if tok in hay_raw or tok_lat in hay_lat:
                score += 3 if any(ch.isdigit() for ch in tok) else 1
        if score > 0:
            scored.append((score, item))

    scored.sort(key=lambda pair: (-pair[0], pair[1]["name"]))
    return {
        "ok": True,
        "query": query,
        "client_id": snap["client_id"],
        "tokens": q_tokens,
        "items": [dict(it, score=sc) for sc, it in scored],
    }


def handle_construction_search(request):
    q = (request.GET.get("q") or "").strip()
    raw_cid = (request.GET.get("client_id") or "").strip()
    cid = int(raw_cid) if raw_cid.isdigit() else None
    return JsonResponse(search_construction_items(q, cid))
