import re
from storage_control.models import KeyAliasRegistry

def match_key_alias_registry(lines: list[str], title: str = "") -> list[str]:
    blob = " ".join([title or ""] + list(lines[:100]))
    low = blob.lower()
    matched: list[str] = []
    seen: set[str] = set()

    for row in KeyAliasRegistry.objects.filter(is_active=True).order_by("id"):
        alias = (row.alias_key or "").strip()
        canon = (row.canonical_key or "").strip()
        scope = (row.scope or "").strip()

        if alias and alias.lower() in low:
            label = f"{alias} -> {canon or scope or 'KEY'}"
            if label not in seen:
                seen.add(label)
                matched.append(label)
            continue

        tail = re.sub(r"^[?\s]+", "", scope)
        if not tail or not re.search(r"\d", tail):
            continue
        rx = re.compile(rf"(?<![A-Za-zА-Яа-я0-9])[A-Za-zА-Яа-я]{{0,4}}{re.escape(tail)}(?![0-9.])")
        m = rx.search(blob)
        if m:
            label = f"{m.group(0)} (реестр #{row.id}: {scope})"
            if label not in seen:
                seen.add(label)
                matched.append(label)
    return matched[:16]
