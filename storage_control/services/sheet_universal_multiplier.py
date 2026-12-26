import re
from django.apps import apps

def _clean_tokens(text: str) -> list[str]:
    stop = {"для", "под", "при", "или", "без", "весь", "все", "найти", "найди", "развей", "куски", "проект", "pdf", "лист", "поз"}
    words = re.findall(r"[а-яa-z0-9\-]{3,}", (text or "").lower())
    out = []
    for w in words:
        if w not in stop and not w.isdigit() and w not in out:
            out.append(w)
    return out[:12]

def extract_everything_from_sheet(file_lines: list[str], user_note: str = "", limit: int = 80) -> list[str]:
    items: list[str] = []
    seen: set[str] = set()
    raw_pool = list(file_lines) + [ln.strip() for ln in (user_note or "").splitlines() if ln.strip()]
    for ln in raw_pool:
        clean = re.sub(r"\s+", " ", (ln or "").strip())
        if len(clean) < 5 or not re.search(r'[а-яa-z0-9]{3,}', clean.lower()):
            continue
        key = clean.lower()[:90]
        if key in seen:
            continue
        seen.add(key)
        items.append(clean[:155])
        if len(items) >= limit:
            break
    return items

def enrich_sheet_with_db_logic(sheet_items: list[str], exclude_client_id: int = 0) -> list[dict]:
    skip_prefix = f"[#{int(exclude_client_id)} " if exclude_client_id else ""
    docs: list[tuple[str, str]] = []
    inv: dict[str, list[int]] = {}
    for model_name in ("materialpricecatalog", "purchaserequest"):
        try:
            model = apps.get_model("storage_control", model_name)
        except LookupError:
            continue
        tfields = [f.name for f in model._meta.fields if f.get_internal_type() in ("CharField", "TextField")]
        if not tfields:
            continue
        for obj in model.objects.order_by("-id")[:120]:
            blob = " | ".join(str(getattr(obj, fn, "") or "").strip() for fn in tfields if getattr(obj, fn, ""))
            if not blob or (skip_prefix and skip_prefix in blob):
                continue
            doc_idx = len(docs)
            docs.append((model._meta.object_name, re.sub(r"\s+", " ", blob)[:110]))
            for tok in set(_clean_tokens(blob)):
                inv.setdefault(tok, []).append(doc_idx)

    enriched = []
    for item in sheet_items:
        toks = set(_clean_tokens(item))
        best_note = "Принято с листа · расчёт по норме и калибровке"
        if len(toks) >= 2:
            votes: dict[int, int] = {}
            for tok in toks:
                for d_i in inv.get(tok, ()):
                    votes[d_i] = votes.get(d_i, 0) + 1
            if votes:
                top_i, hits = max(votes.items(), key=lambda kv: kv[1])
                if hits >= 2:
                    src_name, snippet = docs[top_i]
                    best_note = f"+{src_name} ({hits} совп.): {snippet}"
        enriched.append({"sheet": item, "logic": best_note[:160]})
    return enriched
