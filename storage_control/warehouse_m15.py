import hashlib, time
from django.http import HttpResponse
from storage_control.models import PurchaseRequest, KeyChangeAuditLog
from storage_control.services.active_client_sync import get_active_client
from storage_control.services.dag_montecarlo_engine import load_and_validate_yaml

def warehouse_m15_view(request):
    ctx = get_active_client()
    nodes = load_and_validate_yaml().get("nodes", [])
    items = list(PurchaseRequest.objects.order_by("-id")[:15])
    sel_id = int(request.GET.get("item_id", 0) or (items[0].id if items else 0))
    cur_item = next((x for x in items if x.id == sel_id), items[0] if items else None)
    node_code = request.GET.get("node_code", nodes[0]["code"] if nodes else "NODE-01-PREP").strip()
    bbox_str = request.GET.get("bbox", "120,80,340,210").strip()
    brigade = request.GET.get("brigade", "BRIGADE-01").strip()
    issue_qty = request.GET.get("qty", str(getattr(cur_item, "required_qty", 1) if cur_item else 1)).strip()
    try:
        bx1, by1, bx2, by2 = [max(4, min(280, int(int(v) * 0.6))) for v in bbox_str.split(",")[:4]]
        bw, bh = max(24, bx2 - bx1), max(18, by2 - by1)
    except Exception:
        bx1, by1, bw, bh = 165, 36, 110, 56

    m15_card = ""
    if request.GET.get("issue_m15") == "1" and cur_item:
        m15_num = f"M15-{cur_item.id}-{int(time.time()) % 10000}"
        qr_payload = f"M15|{m15_num}|NODE:{node_code}|BBOX:[{bbox_str}]|QTY:{issue_qty}|TO:{brigade}"
        h = hashlib.sha256(qr_payload.encode("utf-8")).hexdigest()
        KeyChangeAuditLog.objects.create(action="WAREHOUSE_M15_ISSUED", canonical_key=f"{m15_num}|{node_code}", old_alias=f"BBOX:[{bbox_str}] | {cur_item.material_name[:32]} ({issue_qty} {cur_item.unit})", new_alias=brigade[:60], scope="warehouse_m15")
        cells = "".join(f"<rect x='{12+(i%9)*10}' y='{12+(i//9)*10}' width='8' height='8' fill='#0f172a'/>" for i, ch in enumerate(h[:81]) if int(ch, 16) % 2 == 0)
        qr_svg = f"<svg width='112' height='112' viewBox='0 0 112 112' style='background:#fff;border-radius:8px;padding:4px;'><rect x='4' y='4' width='104' height='104' fill='none' stroke='#0f172a' stroke-width='2'/>{cells}</svg>"
        m15_card = f"<div style='background:#064e3b66;border:1px solid #10b981;border-radius:14px;padding:14px;margin-bottom:14px;display:flex;justify-content:space-between;align-items:center;gap:14px;'><div><b>\u041c-15: {m15_num} &middot; \u0423\u0437\u0435\u043b: {node_code} &middot; BBox: [{bbox_str}]</b><br>{cur_item.material_name} &rarr; <b>{brigade}</b> ({issue_qty} {cur_item.unit})<br><code>{qr_payload}</code></div>{qr_svg}</div>"

    mat_name = cur_item.material_name if cur_item else "Item"
    cut1 = f"<svg width='100%' height='124' viewBox='0 0 300 124'><rect x='4' y='4' width='292' height='116' rx='8' fill='#060b16' stroke='#38bdf8' stroke-dasharray='4,3'/><text x='14' y='22' fill='#38bdf8' font-size='10' font-family='monospace'>::cut_1 {node_code} BBox[{bbox_str}]</text><rect x='{bx1}' y='{by1}' width='{bw}' height='{bh}' fill='#f59e0b22' stroke='#f59e0b' stroke-width='2'/><text x='14' y='64' fill='#fff' font-size='11'>{mat_name[:32]}</text></svg>"
    cut2 = f"<svg width='100%' height='124' viewBox='0 0 300 124'><rect x='4' y='4' width='292' height='116' rx='8' fill='#060b16' stroke='#10b981' stroke-dasharray='4,3'/><text x='14' y='22' fill='#34d399' font-size='10' font-family='monospace'>::cut_2 \u041f\u0410\u0421\u041f\u041e\u0420\u0422 &amp; \u0412\u0425\u041e\u0414\u041d\u041e\u0419 \u041a\u041e\u041d\u0422\u0420\u041e\u041b\u042c</text><text x='14' y='64' fill='#fff' font-size='11'>BBox [{bbox_str}] &middot; \u041f\u0440\u0438\u0451\u043c\u043a\u0430 \u043f\u043e \u0422\u0422\u041d \u0438 \u0448\u0438\u043b\u044c\u0434\u0443</text></svg>"
    hist = "".join(f"<tr style='border-bottom:1px solid #1e293b;'><td style='padding:8px;color:#38bdf8;'>{h.canonical_key}</td><td style='padding:8px;'>{h.old_alias}</td><td style='padding:8px;color:#34d399;'>{h.new_alias}</td></tr>" for h in KeyChangeAuditLog.objects.filter(action="WAREHOUSE_M15_ISSUED").order_by("-id")[:8])
    oi = "".join(f"<option value='{x.id}' {'selected' if x.id==sel_id else ''}>#{x.id} {x.material_name[:40]}</option>" for x in items)
    on = "".join(f"<option value='{n['code']}' {'selected' if n['code']==node_code else ''}>{n['code']}</option>" for n in nodes)
    return HttpResponse(f"<!doctype html><html><head><meta charset='utf-8'><title>\u0421\u043a\u043b\u0430\u0434 \u041c-15</title></head><body style='background:#050914;color:#e2e8f0;font-family:system-ui;padding:22px;max-width:1040px;margin:auto;'><h2>\u0412\u0435\u0442\u0432\u044c \u0421\u043a\u043b\u0430\u0434\u0430 &middot; BBox + ::cuts + \u041c-15 QR</h2>{m15_card}<div style='display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-bottom:14px;'><div>{cut1}</div><div>{cut2}</div></div><form method='get' style='display:flex;gap:8px;flex-wrap:wrap;margin-bottom:14px;'><input type='hidden' name='issue_m15' value='1'><select name='item_id'>{oi}</select><select name='node_code'>{on}</select><input name='bbox' value='{bbox_str}' style='width:120px;'><input name='qty' value='{issue_qty}' style='width:60px;'><select name='brigade'><option>BRIGADE-01 (\u041c\u0430\u043b\u044f\u0440\u044b)</option><option>BRIGADE-02 (\u041f\u043b\u0438\u0442\u043e\u0447\u043d\u0438\u043a\u0438)</option><option>BRIGADE-03 (\u041c\u043e\u043d\u0442\u0430\u0436\u043d\u0438\u043a\u0438)</option></select><button type='submit' style='background:#10b981;border:none;padding:8px 14px;font-weight:700;'>\u041c-15 + QR</button></form><table style='width:100%;border-collapse:collapse;'>{hist}</table></body></html>")
