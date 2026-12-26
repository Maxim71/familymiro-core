import html
from django.shortcuts import redirect
from storage_control.ops_models import ObjectStageEvent

DELIVERY_ACTIONS = (
    "DELIVERY_IN_TRANSIT",
    "DELIVERY_ACCEPTED",
    "DELIVERY_SHORTAGE",
)
STATUS_LABELS = {
    "DELIVERY_IN_TRANSIT": ("В пути", "#d97706"),
    "DELIVERY_ACCEPTED": ("Принято", "#059669"),
    "DELIVERY_SHORTAGE": ("Недопоставка", "#dc2626"),
}

def resolve_wagon3_client_id(request) -> int:
    q_cid = (request.GET.get("client_id") or request.POST.get("client_id") or "").strip()
    if q_cid.isdigit():
        return int(q_cid)
    sess = getattr(request, "session", None)
    if sess:
        for key in ("prorab_pass_cid", "active_client_id"):
            val = str(sess.get(key) or "").strip()
            if val.isdigit():
                return int(val)
    from storage_control.services.fleet_standby_dispatcher import get_fleet_state
    return int(get_fleet_state()["active_id"] or 0)

def handle_wagon3_delivery_post(request, cid: int):
    act = (request.POST.get("delivery_action") or "").strip()
    if cid <= 0 or act not in ("add_transit", "mark_accepted", "mark_shortage"):
        return None
    actor = (
        request.user.username
        if getattr(request, "user", None) and request.user.is_authenticated
        else "prorab"
    )
    if act == "add_transit":
        note = (request.POST.get("delivery_note") or "").strip()[:220]
        if note:
            ObjectStageEvent.objects.create(
                client_id=cid,
                stage_action="DELIVERY_IN_TRANSIT",
                note=note,
                actor=actor,
            )
    else:
        ev_id = (request.POST.get("event_id") or "").strip()
        target_action = "DELIVERY_ACCEPTED" if act == "mark_accepted" else "DELIVERY_SHORTAGE"
        if ev_id.isdigit():
            ObjectStageEvent.objects.filter(
                id=int(ev_id),
                client_id=cid,
                stage_action__in=DELIVERY_ACTIONS,
            ).update(stage_action=target_action, actor=actor)
    return redirect(request.get_full_path())

def render_wagon3_delivery_box(cid: int, csrf_token: str) -> str:
    if cid <= 0:
        return ""
    events = list(
        ObjectStageEvent.objects.filter(
            client_id=cid,
            stage_action__in=DELIVERY_ACTIONS,
        ).order_by("-id")[:20]
    )
    rows_html = ""
    for ev in events:
        label, color = STATUS_LABELS.get(ev.stage_action, ("В пути", "#475569"))
        actions_html = ""
        if ev.stage_action == "DELIVERY_IN_TRANSIT":
            actions_html = (
                f"<form method='post' style='display:inline;margin-left:6px;'>"
                f"<input type='hidden' name='csrfmiddlewaretoken' value='{csrf_token}'>"
                f"<input type='hidden' name='client_id' value='{cid}'>"
                f"<input type='hidden' name='event_id' value='{ev.id}'>"
                f"<button type='submit' name='delivery_action' value='mark_accepted' "
                f"style='padding:3px 8px;border:none;border-radius:6px;background:#059669;color:#fff;font-size:11px;cursor:pointer;'>Принято</button> "
                f"<button type='submit' name='delivery_action' value='mark_shortage' "
                f"style='padding:3px 8px;border:none;border-radius:6px;background:#dc2626;color:#fff;font-size:11px;cursor:pointer;'>Недопоставка</button>"
                f"</form>"
            )
        rows_html += (
            f"<div style='display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;"
            f"padding:6px 0;border-top:1px solid #e2e8f0;font-size:12px;'>"
            f"<span>{html.escape(ev.note)}</span>"
            f"<span><b style='color:{color};'>{label}</b>{actions_html}</span></div>"
        )
    if not rows_html:
        rows_html = "<div style='font-size:12px;color:#64748b;margin-top:6px;'>По этому объекту доставок пока нет.</div>"

    return (
        "<div style='margin:12px;padding:12px 14px;background:#f8fafc;color:#0f172a;"
        "border:1px solid #cbd5e1;border-radius:10px;font-family:system-ui;'>"
        f"<div style='font-size:12px;font-weight:800;margin-bottom:8px;'>Журнал доставки · Объект #{cid} (В пути &rarr; Принято / Недопоставка)</div>"
        "<form method='post' style='display:flex;gap:6px;flex-wrap:wrap;margin-bottom:6px;'>"
        f"<input type='hidden' name='csrfmiddlewaretoken' value='{csrf_token}'>"
        f"<input type='hidden' name='client_id' value='{cid}'>"
        "<input type='hidden' name='delivery_action' value='add_transit'>"
        "<input type='text' name='delivery_note' required placeholder='Материал, объём и машина (напр. Арматура Ø12, 1.2 т)' "
        "style='flex:1;min-width:210px;padding:6px 9px;border:1px solid #cbd5e1;border-radius:7px;font-size:12px;'>"
        "<button type='submit' style='padding:6px 12px;border:none;border-radius:7px;background:#d97706;color:#fff;font-size:12px;font-weight:700;cursor:pointer;'>В пути</button>"
        f"</form>{rows_html}</div>"
    )
