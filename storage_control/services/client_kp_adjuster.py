import re
from storage_control.models import KeyChangeAuditLog

def toggle_client_done_node(profile_id: int, node_idx: str) -> list[str]:
    scope = f"client_done_nodes_{profile_id}"
    logs = list(KeyChangeAuditLog.objects.filter(scope=scope).order_by("id"))
    current = set(logs[-1].new_alias.split(",")) if logs and logs[-1].new_alias else set()
    current.discard("")
    if node_idx:
        if node_idx in current:
            current.remove(node_idx)
        else:
            current.add(node_idx)
        KeyChangeAuditLog.objects.create(action="CLIENT_NODE_EXCLUDED", canonical_key=f"CLIENT-{profile_id}", old_alias=node_idx, new_alias=",".join(sorted(current)), scope=scope)
    return sorted(current)

def get_client_custom_addons(profile_id: int) -> list[dict]:
    scope = f"client_yozhik_addons_{profile_id}"
    addons = []
    for lg in KeyChangeAuditLog.objects.filter(scope=scope).order_by("id"):
        try:
            parts = lg.new_alias.split("|")
            addons.append({"id": lg.id, "title": lg.old_alias, "qty": parts[0], "rub": int(parts[1]), "approved": lg.action == "CLIENT_ADDON_APPROVED"})
        except Exception:
            pass
    return addons

def yozhik_propose_addon(profile_id: int, prompt: str) -> dict:
    clean = (prompt or "").strip()[:140]
    m = re.search(r"(\d{1,3}(?:[.,]\d+)?)", clean)
    qty = float(m.group(1).replace(",", ".")) if m else 12.0
    unit = "шт." if any(w in clean.lower() for w in ("точк", "двер", "окн", "радиатор", "штук")) else "м²"
    rate = 2400 if "пол" in clean.lower() else (3200 if "шумо" in clean.lower() or "утепл" in clean.lower() else 1950)
    rub = round(qty * rate)
    scope = f"client_yozhik_addons_{profile_id}"
    lg = KeyChangeAuditLog.objects.create(action="CLIENT_ADDON_PROPOSED", canonical_key=f"CLIENT-{profile_id}", old_alias=clean, new_alias=f"{qty} {unit}|{rub}", scope=scope)
    return {"id": lg.id, "title": clean, "qty": f"{qty} {unit}", "rub": rub}

def approve_client_addon(addon_id: int):
    KeyChangeAuditLog.objects.filter(id=addon_id).update(action="CLIENT_ADDON_APPROVED")
