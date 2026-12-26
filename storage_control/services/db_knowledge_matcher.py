import re
from django.apps import apps
from storage_control.models import PurchaseRequest

def _tokens(text: str) -> list[str]:
    stop = {"для", "под", "при", "или", "без", "весь", "все", "найти", "найди", "развей", "куски", "проект", "pdf"}
    words = re.findall(r"[а-яa-z0-9\-]{2,}", (text or "").lower())
    out = []
    for w in words:
        if w not in stop and w not in out:
            out.append(w)
    return out[:14]

def match_accumulated_db(query_text: str, lines: list[str], exclude_client_id: int = 0, limit: int = 30) -> list[dict]:
    seed_tokens = _tokens(query_text + " " + " ".join(lines[:30]))
    if not seed_tokens:
        return []

    hits: list[dict] = []
    seen: set[str] = set()
    skip_prefix = f"[#{int(exclude_client_id)} " if exclude_client_id else ""

    for model in apps.get_models():
        label = model._meta.model_name.lower()
        if label not in ("parsedpage", "purchaserequest", "materialpricecatalog", "keychangeauditlog"):
            continue
        text_fields = [
            f.name
            for f in model._meta.fields
            if f.get_internal_type() in ("CharField", "TextField")
        ]
        if not text_fields:
            continue

        for obj in model.objects.order_by("-id")[:600]:
            blob_parts = [str(getattr(obj, fn, "") or "").strip() for fn in text_fields]
            blob = " | ".join(p for p in blob_parts if p)
            if not blob or (skip_prefix and skip_prefix in blob):
                continue
            low = blob.lower()
            matched = [t for t in seed_tokens if t in low]
            if not matched:
                continue
            short = re.sub(r"\s+", " ", blob)[:145]
            key = short[:70].lower()
            if key in seen:
                continue
            seen.add(key)
            hits.append({
                "source": model._meta.object_name,
                "score": len(matched),
                "text": short,
            })
            if len(hits) >= limit * 3:
                break

    hits.sort(key=lambda x: -x["score"])
    return hits[:limit]
