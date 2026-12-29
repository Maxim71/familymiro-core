import hashlib, time
from django.http import HttpResponse
from storage_control.models import PurchaseRequest, KeyChangeAuditLog
from storage_control.services.active_client_sync import get_active_client
from storage_control.services.dag_montecarlo_engine import load_and_validate_yaml

def warehouse_m15_view(request):
    ctx = get_active_client()
    nodes = load_and_validate_yaml().get("nodes", [])
    tag = f"[#{ctx['id']} "
    scoped = list(PurchaseRequest.objects.filter(material_name__startswith=tag).order_by("-id")[:20])
    items = scoped or list(PurchaseRequest.objects.order_by("-id")[:12])
    sel_id = int(request.GET.get("item_id", 0) or (items[0].id if items else 0))
    cur = next((x for x in items if x.id == sel_id), items[0] if items else None)
    nc = request.GET.get("node_code", nodes[0]["code"] if nodes else "NODE-01-PREP").strip()
    bb = request.GET.get("bbox", "120,80,340,210").strip()
    br = request.GET.get("brigade", "BRIGADE-01").strip()
    qty = request.GET.get("qty", str(getattr(cur, "required_qty", 1) if cur else 1)).strip()
    card = ""
    if request.GET.get("issue_m15") == "1" and cur:
        num = f"M15-{cur.id}-{int(time.time()) % 10000}"
        qr = f"M15|{num}|NODE:{nc}|BBOX:[{bb}]|QTY:{qty}|TO:{br}"
        KeyChangeAuditLog.objects.create(action="WAREHOUSE_M15_ISSUED", canonical_key=f"{num}|{nc}", old_alias=f"BBOX:[{bb}] {cur.material_name[:28]} ({qty} {cur.unit})", new_alias=br[:50], scope="warehouse_m15")
        card = f"<div style='background:#064e3b;padding:12px;border-radius:10px;margin-bottom:12px;'><b>{num}</b> | {nc} | BBox [{bb}] &rarr; <b>{br}</b> ({qty} {cur.unit})<br><code>{qr}</code></div>"
    hist = "".join(f"<tr><td>{h.canonical_key}</td><td>{h.old_alias}</td><td>{h.new_alias}</td></tr>" for h in KeyChangeAuditLog.objects.filter(action="WAREHOUSE_M15_ISSUED").order_by("-id")[:8])
    oi = "".join(f"<option value='{x.id}'>#{x.id} {x.material_name[:32]}</option>" for x in items)
    on = "".join(f"<option value='{n['code']}'>{n['code']}</option>" for n in nodes)
    svg = f"<svg width='260' height='80'><rect x='2' y='2' width='256' height='76' fill='#060b16' stroke='#38bdf8'/><rect x='110' y='24' width='120' height='44' fill='#f59e0b33' stroke='#f59e0b'/><text x='10' y='18' fill='#38bdf8' font-size='10'>::cut {nc} BBox[{bb}]</text></svg>"
    _resp = HttpResponse(f"<html><body style='background:#050914;color:#e2e8f0;font-family:system-ui;padding:20px;'><h2>\u0421\u043a\u043b\u0430\u0434 \u041c-15 &middot; {ctx['name']}</h2>{card}{svg}<form><input type='hidden' name='issue_m15' value='1'><select name='item_id'>{oi}</select><select name='node_code'>{on}</select><input name='bbox' value='{bb}'><input name='qty' value='{qty}'><input name='brigade' value='{br}'><button>\u041c-15 + QR</button></form><table border='1' cellpadding='6'>{hist}</table></body></html>")
    _resp.content += b'<script src="/static/storage_control/wagon_engine_bar.js"></script>'
    return _resp
