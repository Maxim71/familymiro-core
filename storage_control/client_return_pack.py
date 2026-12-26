from django.http import HttpResponse
from storage_control.client_access_adaptive import make_client_access_token
from storage_control.models import PortalComposerProfile
from storage_control.services.proposal_trace_view import build_proposal_trace_and_scroll_canvas

def client_return_pack_view(request, profile_id: int):
    pid = int(profile_id)
    prof = PortalComposerProfile.objects.filter(id=pid).first()
    name = prof.customer_name if prof else f"Объект #{pid}"
    trace_html, scroll_canvas_html = build_proposal_trace_and_scroll_canvas(pid, name)
    tok = make_client_access_token(pid)
    cab_url = f"/client/{pid}/?t={tok}"
    html = (
        f"<!doctype html><html lang='ru'><head><meta charset='utf-8'>"
        f"<meta name='viewport' content='width=device-width,initial-scale=1'>"
        f"<title>Пакет · {name}</title></head>"
        f"<body style='margin:0;background:#f8fafc;color:#0f172a;font-family:system-ui;padding:22px;'>"
        f"<div style='max-width:1040px;margin:auto;'>"
        f"<div style='display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:14px;'>"
        f"<h1 style='margin:0;font-size:20px;'>Объект #{pid}: {name}</h1>"
        f"<a href='{cab_url}' style='padding:9px 14px;border-radius:9px;background:#059669;color:#fff;"
        f"text-decoration:none;font-size:12px;font-weight:800;'>Вернуться в кабинет &rarr;</a></div>"
        f"{trace_html}{scroll_canvas_html}</div></body></html>"
    )
    return HttpResponse(html)
