from storage_control.services.canonical_spec_sanitizer import sanitize_spec_item
import json, os
from datetime import datetime, timezone
from uuid import uuid4
from django.conf import settings

LOG_PATH = os.path.join(settings.MEDIA_ROOT, "wagon1_ltr_telemetry.jsonl")

def _propensity(pos: int, eta: float = 0.7) -> float:
    return 1.0 / (max(1, pos) ** eta)

def _load_item_boosts() -> dict[str, float]:
    boosts: dict[str, float] = {}
    if not os.path.exists(LOG_PATH):
        return boosts
    try:
        with open(LOG_PATH, encoding="utf-8") as f:
            for line in f:
                ev = json.loads(line)
                if ev.get("event") == "click":
                    doc_key = str(ev.get("item_id", ""))
                    pos = int(ev.get("position", 1))
                    boosts[doc_key] = boosts.get(doc_key, 0.0) + (1.0 / _propensity(pos))
    except Exception:
        pass
    return boosts

def rank_wagon1_items(items: list, session_key: str = "anon") -> tuple[str, list[dict]]:
    req_id = str(uuid4())
    boosts = _load_item_boosts()
    scored = []
    for it in items:
        ok_s, clean_nm, clean_q, clean_u = sanitize_spec_item(it.material_name, float(it.required_qty or 1.0), it.unit)
        if not ok_s:
            continue
        it.material_name, it.required_qty, it.unit = clean_nm, clean_q, clean_u
        nm = clean_nm.lower()
        base_score = 1.0
        if any(k in nm for k in ("лифт", "щит", "клапан", "реле", "кабел")):
            base_score += 2.5
        if "аудит" in nm:
            base_score += 5.0
        ltr_boost = boosts.get(str(it.id), 0.0)
        scored.append({"obj": it, "score": round(base_score + ltr_boost, 3), "ltr_boost": round(ltr_boost, 2)})
    scored.sort(key=lambda x: x["score"], reverse=True)
    ranked_rows = []
    for pos, entry in enumerate(scored, 1):
        ranked_rows.append({"obj": entry["obj"], "position": pos, "score": entry["score"], "ltr_boost": entry["ltr_boost"]})
    try:
        os.makedirs(settings.MEDIA_ROOT, exist_ok=True)
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps({"event": "impression", "request_id": req_id, "ts": datetime.now(timezone.utc).isoformat(), "items": [{"item_id": r["obj"].id, "pos": r["position"], "score": r["score"]} for r in ranked_rows]}, ensure_ascii=False) + "\n")
    except Exception:
        pass
    return req_id, ranked_rows

def log_wagon1_click(request_id: str, item_id: int, position: int) -> None:
    try:
        os.makedirs(settings.MEDIA_ROOT, exist_ok=True)
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps({"event": "click", "request_id": request_id, "item_id": item_id, "position": position, "ts": datetime.now(timezone.utc).isoformat()}, ensure_ascii=False) + "\n")
    except Exception:
        pass


def collect_wagon1_signals(doc_model, purchase_model, items_preview: list, session_key: str = "anon") -> dict:
    from storage_control.services.input_calibrator import audit_all_tomes_integrity
    signals_status = []
    try:
        req_id, ranked = rank_wagon1_items(items_preview, session_key=session_key)
        signals_status.append({"code": "SIG-LTR", "label": "Ранжирование позиций", "ok": True, "count": len(ranked)})
    except Exception as exc:
        req_id, ranked = "fallback-0000", []
        signals_status.append({"code": "SIG-LTR", "label": "Ранжирование позиций", "ok": False, "err": str(exc)[:80]})
    try:
        alerts = audit_all_tomes_integrity(doc_model, purchase_model)
        signals_status.append({"code": "SIG-AUD", "label": "Кросс-аудит титула", "ok": True, "count": len(alerts)})
    except Exception as exc:
        alerts = []
        signals_status.append({"code": "SIG-AUD", "label": "Кросс-аудит титула", "ok": False, "err": str(exc)[:80]})
    return {"request_id": req_id, "ranked_items": ranked, "audit_alerts": alerts, "signals_status": signals_status}
