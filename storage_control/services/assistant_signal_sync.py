import re
import threading
import time
from functools import lru_cache
from pathlib import Path

from django.http import JsonResponse

RULES_FILE = Path("storage_control/data/learned_routing_rules.json")


class Signal:
    def __init__(self, initial):
        self._value = initial
        self._subs = []

    @property
    def value(self):
        return self._value

    def subscribe(self, fn):
        if fn not in self._subs:
            self._subs.append(fn)
        return fn

    def set(self, new_value):
        self._value = new_value
        for fn in list(self._subs):
            fn(new_value)


def get_rules_rev() -> int:
    try:
        return RULES_FILE.stat().st_mtime_ns
    except OSError:
        return 0


@lru_cache(maxsize=2048)
def _classify_cached(norm_text: str, qty: float, unit: str, rules_rev: int) -> dict:
    from storage_control.services.pin_card_addon import build_pin_addon
    from storage_control.services.smart_route_learner import classify_spec_line

    addon = build_pin_addon(norm_text, qty, unit)
    if addon:
        return {"ok": True, "line": norm_text, "kind": "pin_ab", "pin": addon, "rules_rev": rules_rev}
    route = classify_spec_line(norm_text)
    return {
        "ok": True,
        "line": norm_text,
        "kind": "position",
        "qty": qty,
        "unit": unit,
        "bucket": route.get("bucket", "companion_mat"),
        "partner_pool": route.get("partner_pool", ""),
        "rules_rev": rules_rev,
    }


def LeanLean(raw_line, qty=0.0, unit="шт.") -> dict:
    text = re.sub(r"\s+", " ", str(raw_line or "")).strip()
    if not text:
        return {"ok": False, "line": "", "kind": "empty", "rules_rev": get_rules_rev()}
    q_val = round(float(qty or 0.0), 3)
    u_val = str(unit or "шт.").strip() or "шт."
    return dict(_classify_cached(text, q_val, u_val, get_rules_rev()))


list_signal = Signal([])
result_signal = Signal({})
_last_snap = {"data": {}}
_warmup_started = False
_warmup_lock = threading.Lock()


def _rebuild_result(items):
    snap = _last_snap["data"]
    rev = get_rules_rev()
    result_signal.set({
        "ok": True,
        "signal": "Signal(list)->{}",
        "rules_rev": rev,
        "client_id": snap.get("client_id", 0),
        "counts": snap.get("counts", {}),
        "list": [
            LeanLean(x.get("name"), x.get("qty", 0.0), x.get("unit", "шт.")) if isinstance(x, dict) else LeanLean(x)
            for x in items
        ],
        "ks2_ks3": snap.get("ks2_ks3_rows", []),
        "journals": snap.get("journal_rows", []),
        "pin_ab": snap.get("pin_rows", []),
    })


list_signal.subscribe(_rebuild_result)


def refresh_assistant_signal(client_id=None) -> dict:
    from storage_control.services.unified_sync_snapshot import build_unified_snapshot

    snap = build_unified_snapshot(client_id)
    _last_snap["data"] = snap
    list_signal.set(snap.get("kp_rows", []))
    return result_signal.value


def start_assistant_warmup(interval_sec: int = 20):
    global _warmup_started
    with _warmup_lock:
        if _warmup_started:
            return
        _warmup_started = True

    def _loop():
        from django.db import close_old_connections

        while True:
            try:
                close_old_connections()
                refresh_assistant_signal()
            except Exception:
                pass
            time.sleep(max(5, int(interval_sec)))

    threading.Thread(target=_loop, name="fm-assistant-warmup", daemon=True).start()


def handle_assistant_signal(request):
    start_assistant_warmup()
    one_line = (request.GET.get("line") or "").strip()
    if one_line:
        q_raw = (request.GET.get("qty") or "0").replace(",", ".")
        q_val = float(q_raw) if q_raw.replace(".", "", 1).isdigit() else 0.0
        return JsonResponse(LeanLean(one_line, q_val, request.GET.get("unit") or "шт."))
    raw_cid = (request.GET.get("client_id") or "").strip()
    cid = int(raw_cid) if raw_cid.isdigit() else None
    return JsonResponse(refresh_assistant_signal(cid))


def inject_assistant_signal(request, resp):
    start_assistant_warmup()
    ctype = resp.get("Content-Type", "")
    if resp.status_code != 200 or "text/html" not in ctype or getattr(resp, "streaming", False):
        return resp
    payload = refresh_assistant_signal()
    c = payload.get("counts", {})
    text = resp.content.decode("utf-8", errors="ignore")
    text = re.sub(
        r"Проверено\s+\d+\s+позиций",
        f"Проверено {c.get('kp', 0)} чистых позиций (КС-2: {c.get('ks2_ks3', 0)}, Журналы: {c.get('journals', 0)}, PIN: {c.get('pin_ab', 0)})",
        text,
    )
    resp.content = text.encode("utf-8")
    if "Content-Length" in resp:
        resp["Content-Length"] = str(len(resp.content))
    resp["Cache-Control"] = "no-store"
    return resp
