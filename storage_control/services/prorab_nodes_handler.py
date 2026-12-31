import html
import json
import re
from datetime import datetime
from pathlib import Path

from django.http import JsonResponse

INBOX_PATH = Path("storage_control/data/prorab_nodes_inbox.json")


def _load_scoped():
    if not INBOX_PATH.is_file():
        return {}
    raw = json.loads(INBOX_PATH.read_text(encoding="utf-8"))
    return raw if isinstance(raw, dict) else {}


def _save_scoped(data):
    INBOX_PATH.parent.mkdir(parents=True, exist_ok=True)
    INBOX_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def handle_close_prorab_node(request):
    from storage_control.ops_models import ObjectStageEvent
    from storage_control.services.fleet_standby_dispatcher import get_fleet_state

    fm_id = (request.POST.get("fm_id") or "").strip()
    cid_raw = (request.POST.get("client_id") or "").strip()
    cid = int(cid_raw) if cid_raw.isdigit() else int(get_fleet_state().get("active_id") or 0)

    scoped = _load_scoped()
    items = scoped.get(str(cid), [])
    closed_title = fm_id
    for it in items:
        if it.get("fm_id") == fm_id:
            it["status"] = "closed"
            it["closed_at"] = datetime.now().isoformat(timespec="minutes")
            closed_title = it.get("title") or fm_id
    scoped[str(cid)] = items
    _save_scoped(scoped)

    if cid > 0:
        ObjectStageEvent.objects.create(
            client_id=cid,
            stage_action="STAGE_DONE",
            note=f"Закрыто прорабом (двигает склад и ГПР): {closed_title[:140]}",
        )
    return JsonResponse({"ok": True, "client_id": cid, "closed": fm_id})


def inject_wagon3_nodes(request, resp):
    from storage_control.services.fleet_standby_dispatcher import get_fleet_state

    ctype = resp.get("Content-Type", "")
    if resp.status_code != 200 or "text/html" not in ctype or getattr(resp, "streaming", False):
        return resp

    q_cid = (request.GET.get("client_id") or "").strip()
    cid = int(q_cid) if q_cid.isdigit() else int(get_fleet_state().get("active_id") or 0)
    all_nodes = _load_scoped().get(str(cid), [])
    open_nodes = [n for n in all_nodes if n.get("status") != "closed"]
    done_cnt = len(all_nodes) - len(open_nodes)
    if not open_nodes and not done_cnt:
        return resp

    card_parts = []
    for n in open_nodes:
        fid = html.escape(str(n.get("fm_id") or ""))
        title = html.escape(str(n.get("title") or ""))
        qty = html.escape(str(n.get("qty") or ""))
        prep = html.escape(str(n.get("prep") or ""))
        dec = html.escape(str(n.get("decision") or ""))
        card_parts.append(
            "<div style='padding:8px 10px;border-radius:8px;background:#0f172a;"
            "border:1px solid #1d4ed8;margin-top:6px;display:flex;justify-content:space-between;"
            "gap:10px;align-items:center;flex-wrap:wrap;'>"
            f"<div><b style='color:#93c5fd;'>{fid} - {title} ({qty})</b>"
            f"<div style='font-size:12px;color:#e2e8f0;margin-top:3px;'><b>Подготовка:</b> {prep}</div>"
            f"<div style='font-size:12px;color:#6ee7b7;'><b>Решение:</b> {dec}</div></div>"
            f"<button type='button' data-cid='{cid}' data-fmid='{fid}' "
            "onclick=\"fetch('/api/close-prorab-node/',{method:'POST',"
            "headers:{'Content-Type':'application/x-www-form-urlencoded'},"
            "body:'client_id='+this.dataset.cid+'&fm_id='+encodeURIComponent(this.dataset.fmid)})"
            ".then(function(){location.reload();})\" "
            "style='padding:6px 10px;border:none;border-radius:7px;background:#0f766e;"
            "color:#fff;font-size:12px;font-weight:700;cursor:pointer;'>"
            "Закрыть -> склад и ГПР</button></div>"
        )

    box = (
        "<div style='margin:10px 16px;padding:12px;border-radius:10px;background:#060c1a;"
        "border:1px solid #2563eb;color:#e2e8f0;font-family:system-ui;font-size:13px;'>"
        f"<b>Объект #{cid}: в работе {len(open_nodes)}, закрыто в ГПР/склад {done_cnt}</b>"
        + "".join(card_parts)
        + "</div>"
    ).encode("utf-8")

    mb = re.search(rb"<body[^>]*>", resp.content, flags=re.I)
    if mb:
        resp.content = resp.content[: mb.end()] + box + resp.content[mb.end() :]
        if "Content-Length" in resp:
            resp["Content-Length"] = str(len(resp.content))
    resp["Cache-Control"] = "no-store"
    return resp
