from storage_control.services.client_kp_adjuster import toggle_client_done_node, get_client_custom_addons, yozhik_propose_addon, approve_client_addon
from storage_control.services.active_client_sync import get_active_client, register_and_sync_new_client
from django.http import HttpResponse
from storage_control.models import PortalComposerProfile, KeyChangeAuditLog
from storage_control.services.finishing_estimator_yozhik import build_house_finishing_kp

PRICE_DELTA = {"SPC": 0, "Parquet": 115000, "Laminate33": -42000, "Tile60x60": 0, "Tile120x60": 38000, "Mosaic": 24000, "Flizelin": 0, "Paintable": 32000, "Danke_Moeller": 18500, "Manipulator": 14500, "Staged_Delivery": 9000, "Pickup": 0}
LABELS = {
    "SPC": "\u041a\u0432\u0430\u0440\u0446\u0432\u0438\u043d\u0438\u043b SPC", "Parquet": "\u041f\u0430\u0440\u043a\u0435\u0442\u043d\u0430\u044f \u0434\u043e\u0441\u043a\u0430", "Laminate33": "\u041b\u0430\u043c\u0438\u043d\u0430\u0442 33 \u043a\u043b.",
    "Tile60x60": "\u041a\u0435\u0440\u0430\u043c\u043e\u0433\u0440\u0430\u043d\u0438\u0442 60x60", "Tile120x60": "\u041a\u0440\u0443\u043f\u043d\u044b\u0439 120x60", "Mosaic": "\u041f\u043b\u0438\u0442\u043a\u0430 + \u043c\u043e\u0437\u0430\u0438\u043a\u0430",
    "Flizelin": "\u0424\u043b\u0438\u0437\u0435\u043b\u0438\u043d\u043e\u0432\u044b\u0435 \u043e\u0431\u043e\u0438", "Paintable": "\u041e\u0431\u043e\u0438 \u043f\u043e\u0434 \u043f\u043e\u043a\u0440\u0430\u0441\u043a\u0443", "Danke_Moeller": "\u041f\u043e\u0434\u043e\u043a\u043e\u043d\u043d\u0438\u043a\u0438 Danke/Moeller",
    "Manipulator": "\u041c\u0430\u043d\u0438\u043f\u0443\u043b\u044f\u0442\u043e\u0440 (+14 500 \u20bd)", "Staged_Delivery": "\u041f\u043e\u044d\u0442\u0430\u043f\u043d\u044b\u0439 \u043f\u043e\u0434\u0432\u043e\u0437 (+9 000 \u20bd)", "Pickup": "\u0421\u0430\u043c\u043e\u0432\u044b\u0432\u043e\u0437 (0 \u20bd)",
    "Step_Pay": "\u041f\u043e\u044d\u0442\u0430\u043f\u043d\u0430\u044f \u043e\u043f\u043b\u0430\u0442\u0430 \u043f\u043e \u043f\u0440\u0438\u0451\u043c\u043a\u0435", "Official_Contract": "\u0414\u043e\u0433\u043e\u0432\u043e\u0440 + \u0447\u0435\u043a\u0438", "Direct_Receipts": "\u0417\u0430\u043a\u0443\u043f\u043a\u0430 \u043f\u043e \u0447\u0435\u043a\u0430\u043c \u0434\u0438\u043b\u0435\u0440\u0430",
}

def _get_client_state(pid: int) -> dict:
    state = {"FLOOR": "SPC", "TILE": "Tile60x60", "WALL": "Flizelin", "SILL": "Danke_Moeller", "LOGISTICS": "Staged_Delivery", "PARTNER": "Step_Pay"}
    for k, v in KeyChangeAuditLog.objects.filter(canonical_key=f"CLIENT-{pid}", scope="client_cabinet").order_by("id").values_list("old_alias", "new_alias"):
        if k in state:
            state[k] = v
    return state

def _bp_empty_client_guard(request):
    from django.db import connection
    from django.http import HttpResponse

    with connection.cursor() as cur:
        cur.execute("SELECT COUNT(*) FROM bp_nodes WHERE node_type = 'material'")
        row = cur.fetchone()
    if row and int(row[0] or 0) > 0:
        return None

    html = """<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>\u041a\u0430\u0431\u0438\u043d\u0435\u0442 \u0437\u0430\u043a\u0430\u0437\u0447\u0438\u043a\u0430 \u2014 0 \u20bd</title>
<style>
  body { margin:0; min-height:100vh; display:flex; align-items:center; justify-content:center; background:#f8fafc; color:#0f172a; font:15px/1.5 system-ui,sans-serif; padding:20px; }
  .box { width:100%; max-width:520px; background:#fff; border:1px solid #cbd5e1; border-radius:16px; padding:26px 24px; box-shadow:0 8px 28px rgba(15,23,42,.06); }
  h1 { margin:0 0 6px; font-size:21px; }
  .kpi { display:flex; gap:12px; margin:14px 0 18px; }
  .pill { flex:1; background:#f1f5f9; border-radius:10px; padding:10px 12px; font-size:13px; }
  .pill b { display:block; font-size:18px; margin-top:2px; }
  .btn { display:block; text-align:center; padding:11px 14px; border-radius:10px; text-decoration:none; font-weight:600; margin-bottom:8px; }
  .pri { background:#0284c7; color:#fff; }
  .sec { background:#e2e8f0; color:#0f172a; }
</style>
</head>
<body>
  <div class="box">
    <h1>\u041d\u043e\u0432\u044b\u0439 \u043e\u0431\u044a\u0435\u043a\u0442 \u0435\u0449\u0451 \u043d\u0435 \u0437\u0430\u0433\u0440\u0443\u0436\u0435\u043d</h1>
    <div class="kpi">
      <div class="pill">\u041f\u043e\u0437\u0438\u0446\u0438\u0439<b>0</b></div>
      <div class="pill">\u0421\u043c\u0435\u0442\u0430<b>0 \u20bd</b></div>
      <div class="pill">\u0421\u0434\u0430\u043d\u043e<b>0</b></div>
    </div>
    <a class="btn pri" href="/new-client/">\u041d\u0430\u0447\u0430\u0442\u044c \u0440\u0430\u0441\u0447\u0451\u0442 \u043e\u0431\u044a\u0435\u043a\u0442\u0430</a>
    <a class="btn sec" href="/intake/">\u0417\u0430\u0433\u0440\u0443\u0437\u0438\u0442\u044c PDF / Excel / DWG</a>
    <a class="btn sec" href="/market-hub/seo/">\u041f\u043e\u0434\u043e\u0431\u0440\u0430\u0442\u044c \u043c\u0430\u0442\u0435\u0440\u0438\u0430\u043b\u044b</a>
  </div>
</body>
</html>"""
    return HttpResponse(html)

def client_cabinet_view(request, profile_id=None):
    _empty = _bp_empty_client_guard(request)
    if _empty is not None:
        return _empty
    prof = PortalComposerProfile.objects.filter(id=profile_id).first() if profile_id else PortalComposerProfile.objects.order_by("-id").first()
    raw_name = prof.customer_name if prof else ""
    cname = "\u0420\u044b\u0431\u043a\u0438\u043d \u2014 \u0427\u0430\u0441\u0442\u043d\u044b\u0439 \u0434\u043e\u043c" if (not raw_name or "FamilyMiro" in raw_name) else raw_name
    pid = getattr(prof, "id", 1)
    notice = ""
    for key in ("floor", "tile", "wall", "sill", "logistics", "partner"):
        val = request.GET.get(key, "").strip()
        if val:
            KeyChangeAuditLog.objects.create(action="CLIENT_CHOICE", canonical_key=f"CLIENT-{pid}", old_alias=key.upper(), new_alias=val[:60], scope="client_cabinet")
            notice = f"&#9989; \u0412\u044b\u0431\u0440\u0430\u043d\u043e: <b>{LABELS.get(val, val)}</b>"

    q_ans = request.GET.get("kp_q", "").strip()
    if q_ans:
        KeyChangeAuditLog.objects.create(action="CLIENT_PUSH_ALERT", canonical_key=f"CLIENT-{pid}", old_alias="KP_QUESTION", new_alias=q_ans[:90], scope="manager_push")
        notice = f"&#128276; \u041e\u0442\u0432\u0435\u0442 \u043e\u0442\u043f\u0440\u0430\u0432\u043b\u0435\u043d \u043c\u0430\u0441\u0442\u0435\u0440\u0443 (Push): <b>{q_ans}</b>"

    if request.GET.get("approve") == "1":
        KeyChangeAuditLog.objects.create(action="CLIENT_APPROVED", canonical_key=f"CLIENT-{pid}", old_alias="FINAL_KP", new_alias="APPROVED", scope="client_cabinet")
        from storage_control.models import PurchaseRequest
        DocM = PurchaseRequest._meta.get_field("document").related_model
        doc = DocM.objects.order_by("-id").first()
        if doc:
            for r in kp["rows"]:
                PurchaseRequest.objects.get_or_create(document=doc, material_name=f"[\u041f\u0430\u0440\u0442\u043d\u0451\u0440\u044b / {cname[:20]}] {r['zone'][:60]}", defaults={"required_qty": r["qty"], "unit": r["unit"]})
        KeyChangeAuditLog.objects.create(action="CLIENT_PUSH_ALERT", canonical_key=f"CLIENT-{pid}", old_alias="APPROVED_KP", new_alias=f"\u041a\u041f \u0441\u043e\u0433\u043b\u0430\u0441\u043e\u0432\u0430\u043d\u043e ({final_total:,.0f} \u20bd) -> \u043f\u0435\u0440\u0435\u0434\u0430\u043d\u043e \u0432 \u0437\u0430\u043a\u0443\u043f\u043a\u0443", scope="manager_push")
        notice = "&#9989; \u041a\u041f \u0441\u043e\u0433\u043b\u0430\u0441\u043e\u0432\u0430\u043d\u043e! \u041f\u043e\u0437\u0438\u0446\u0438\u0438 \u043f\u0435\u0440\u0435\u0434\u0430\u043d\u044b \u0432 \u0412\u0438\u0442\u0440\u0438\u043d\u0443 \u043f\u0430\u0440\u0442\u043d\u0451\u0440\u043e\u0432 \u0438 \u0441\u043d\u0430\u0431\u0436\u0435\u043d\u0438\u0435."

    if request.GET.get("export") == "dxf":
        import io
        try:
            import ezdxf
            doc_dxf = ezdxf.new("R2010")
            msp = doc_dxf.modelspace()
            msp.add_lwpolyline([(0, 0), (10000, 0), (10000, 9000), (0, 9000), (0, 0)], dxfattribs={"layer": "WALLS_OUTER"})
            msp.add_line((4500, 0), (4500, 9000), dxfattribs={"layer": "PARTITIONS"})
            msp.add_line((0, 4800), (10000, 4800), dxfattribs={"layer": "PARTITIONS"})
            msp.add_text("HOUSE PLAN 90 m2 | WALLS 270 m2 | FAMILYMIRO CAD", dxfattribs={"height": 250}).set_placement((400, 9300))
            buf = io.StringIO()
            doc_dxf.write(buf)
            raw_dxf = buf.getvalue()
        except Exception:
            raw_dxf = "0\nSECTION\n2\nENTITIES\n0\nLINE\n8\nWALLS\n10\n0\n20\n0\n11\n10000\n21\n9000\n0\nENDSEC\n0\nEOF\n"
        resp = HttpResponse(raw_dxf, content_type="application/dxf")
        resp["Content-Disposition"] = 'attachment; filename="Plan_90m2_270m2_walls.dxf"'
        return resp

    st = _get_client_state(pid)
    done_nodes = toggle_client_done_node(pid, request.GET.get("toggle_done", "").strip())
    yozhik_note = ""
    if request.GET.get("yozhik_add", "").strip():
        prop = yozhik_propose_addon(pid, request.GET.get("yozhik_add", ""))
        yozhik_note = f"&#129428; <b>Ёжик внедрил позицию:</b> {prop['title']} ({prop['qty']}) &mdash; <b>+{prop['rub']:,} &#8381;</b>. Нажмите «Согласовать» ниже!"
    if request.GET.get("approve_addon", "").isdigit():
        approve_client_addon(int(request.GET.get("approve_addon")))
        yozhik_note = "&#9989; <b>Дополнение согласовано и зафиксировано в вашем КП!</b>"
    custom_addons = get_client_custom_addons(pid)

    prorab_done = list(KeyChangeAuditLog.objects.filter(action="PRORAB_STAGE_DONE").order_by("-id").values_list("new_alias", flat=True)[:3])
    prorab_badge = ("&#9989; \u0421\u0434\u0430\u043d\u043e \u043f\u0440\u043e\u0440\u0430\u0431\u043e\u043c: <b>" + ", ".join(prorab_done) + "</b>") if prorab_done else "\u042d\u0442\u0430\u043f 1 \u0432 \u0440\u0430\u0431\u043e\u0442\u0435 \u0443 \u043c\u0430\u0441\u0442\u0435\u0440\u0430"

    _ctx = get_active_client(pid)
    kp = build_house_finishing_kp(area_m2=_ctx["area_m2"], client_name=cname, save_to_db=False)
    excluded_sum = sum(float(r["sum_rub"]) for idx, r in enumerate(kp["rows"]) if str(idx) in done_nodes)
    addons_sum = sum(int(a["rub"]) for a in custom_addons)
    kp["total_rub"] = max(0.0, float(kp["total_rub"]) - excluded_sum + addons_sum)

    final_total = kp["total_rub"] + sum(PRICE_DELTA.get(v, 0) for v in st.values())
    pub = KeyChangeAuditLog.objects.filter(canonical_key=f"CLIENT-{pid}", action="MANAGER_KP_PUBLISHED").order_by("-id").first()
    if pub and pub.new_alias.isdigit():
        final_total = int(pub.new_alias) + sum(PRICE_DELTA.get(v, 0) for v in st.values())
    s1, s2, s3 = round(final_total * 0.35 * 0.90), round(final_total * 0.30 * 0.90), round(final_total * 0.25 * 0.90)
    reserve_10 = final_total - (s1 + s2 + s3)
    rows_html = "".join(
        f"<tr style='border-bottom:1px solid #e2e8f0;'>"
        f"<td style='padding:10px;font-weight:700;'>{r['zone']}</td>"
        f"<td style='padding:10px;font-size:13px;'>{r['work']}<br><small style='color:#64748b;'>\u0427\u0435\u0440\u043d\u043e\u0432\u044b\u0435 \u0432\u043a\u043b\u044e\u0447\u0435\u043d\u044b &middot; \u0427\u0438\u0441\u0442\u043e\u0432\u043e\u0439: <i>{r['material']}</i></small></td>"
        f"<td style='padding:10px;text-align:right;'>{r['qty']} {r['unit']}</td>"
        f"<td style='padding:10px;text-align:right;font-weight:800;color:#059669;'>{round(r['sum_rub']*0.68):,.0f} &#8381;</td>"
        f"<td style='padding:10px;text-align:right;font-size:12px;color:#0284c7;font-weight:700;'>\u041d\u0430 \u0441\u043e\u0433\u043b\u0430\u0441\u043e\u0432\u0430\u043d\u0438\u0438<br><span style='color:#64748b;font-weight:400;'>\u043e\u0442 {round(r['sum_rub']*0.32):,.0f} &#8381; (\u043f\u043e \u0447\u0435\u043a\u0430\u043c)</span></td>"
        f"</tr>"
        for r in kp["rows"]
    )


    ask_y = request.GET.get("ask_yozhik", "").strip()
    yozhik_reply = "\U0001f994 <b>\u0401\u0436\u0438\u043a-\u0441\u043e\u0432\u0435\u0442\u043d\u0438\u043a:</b> \u0412 \u0432\u0430\u0448\u0435 \u041a\u041f \u0443\u0436\u0435 \u0432\u043a\u043b\u044e\u0447\u0435\u043d\u0430 \u0448\u0442\u0443\u043a\u0430\u0442\u0443\u0440\u043a\u0430 <b>270 \u043c&sup2;</b> \u043f\u043e \u043c\u0430\u044f\u043a\u0430\u043c, \u0432\u044b\u0431\u0440\u0430\u043d\u043d\u044b\u0435 \u043c\u0430\u0442\u0435\u0440\u0438\u0430\u043b\u044b \u0438 \u0437\u0430\u0449\u0438\u0442\u0430 <b>10%</b>. \u0421\u043f\u0440\u043e\u0441\u0438\u0442\u0435 \u043c\u0435\u043d\u044f \u043f\u043e \u043b\u044e\u0431\u043e\u043c\u0443 \u044d\u0442\u0430\u043f\u0443 \u0438\u043b\u0438 \u043c\u0430\u0442\u0435\u0440\u0438\u0430\u043b\u0443!"
    if ask_y:
        ql = ask_y.lower()
        if "\u0448\u0442\u0443\u043a\u0430\u0442\u0443\u0440" in ql:
            yozhik_reply = "\U0001f994 <b>\u0401\u0436\u0438\u043a:</b> \u0428\u0442\u0443\u043a\u0430\u0442\u0443\u0440\u043a\u0430 \u0441\u0442\u0435\u043d <b>270 \u043c&sup2;</b> \u0432\u044b\u043f\u043e\u043b\u043d\u044f\u0435\u0442\u0441\u044f \u043f\u043e \u043c\u0430\u044f\u043a\u0430\u043c 6 \u043c\u043c \u0441 \u0433\u0440\u0443\u043d\u0442\u043e\u0432\u043a\u043e\u0439 \u0438 \u043f\u0440\u043e\u0432\u0435\u0440\u043a\u043e\u0439 \u0433\u0435\u043e\u043c\u0435\u0442\u0440\u0438\u0438 \u043f\u043e \u0421\u041f 71.13330."
        elif "\u0441\u0442\u0440\u0430\u0445\u043e\u0432" in ql or "10%" in ql:
            yozhik_reply = f"\U0001f994 <b>\u0401\u0436\u0438\u043a:</b> \u0412\u0430\u0448 \u0441\u0442\u0440\u0430\u0445\u043e\u0432\u043e\u0439 \u0440\u0435\u0437\u0435\u0440\u0432 <b>{reserve_10:,.0f} &#8381; (10%)</b> \u043e\u0441\u0442\u0430\u0451\u0442\u0441\u044f \u0443 \u0432\u0430\u0441 \u0434\u043e \u043f\u043e\u043b\u043d\u043e\u0439 \u0444\u0438\u043d\u0430\u043b\u044c\u043d\u043e\u0439 \u0441\u0434\u0430\u0447\u0438 \u0432\u0441\u0435\u0445 \u043a\u043e\u043c\u043d\u0430\u0442."
        else:
            yozhik_reply = f"\U0001f994 <b>\u0401\u0436\u0438\u043a:</b> \u041f\u043e \u0432\u0430\u0448\u0435\u043c\u0443 \u0432\u043e\u043f\u0440\u043e\u0441\u0443 \u00ab{ask_y}\u00bb: \u0438\u0442\u043e\u0433\u043e\u0432\u044b\u0439 \u0431\u044e\u0434\u0436\u0435\u0442 <b>{final_total:,.0f} &#8381;</b>, \u043f\u043e\u044d\u0442\u0430\u043f\u043d\u043e 35%/30%/25% + 10% \u0433\u0430\u0440\u0430\u043d\u0442\u0438\u0438."
    yozhik_box = f"<div style='background:#f0f9ff;border:1px solid #7dd3fc;border-radius:14px;padding:12px 16px;margin-bottom:14px;'><div style='font-size:13px;color:#0c4a6e;margin-bottom:8px;'>{yozhik_reply}</div><form method='get' style='display:flex;gap:8px;'><input type='hidden' name='view' value='{request.GET.get('view','')}'><input type='text' name='ask_yozhik' placeholder='\u0421\u043f\u0440\u043e\u0441\u0438\u0442\u044c \u0401\u0436\u0438\u043a\u0430 \u043f\u043e \u0441\u043c\u0435\u0442\u0435, \u0448\u0442\u0443\u043a\u0430\u0442\u0443\u0440\u043a\u0435, \u043c\u0430\u0442\u0435\u0440\u0438\u0430\u043b\u0430\u043c \u0438\u043b\u0438 \u0433\u0430\u0440\u0430\u043d\u0442\u0438\u0438...' style='flex:1;padding:8px 12px;border-radius:8px;border:1px solid #bae6fd;font-size:13px;'><button type='submit' style='padding:8px 16px;border-radius:8px;border:none;background:#0284c7;color:#fff;font-weight:700;font-size:13px;cursor:pointer;'>&#129428; \u0421\u043f\u0440\u043e\u0441\u0438\u0442\u044c</button></form></div>"


    q_txt = request.GET.get("ask_ai", "").strip()
    ai_reply = ""
    if q_txt:
        ql = q_txt.lower()
        KeyChangeAuditLog.objects.create(action="CLIENT_PUSH_ALERT", canonical_key=f"CLIENT-{pid}", old_alias="AI_ASK", new_alias=q_txt[:80], scope="manager_push")
        if any(w in ql for w in ("\u0448\u0442\u0443\u043a\u0430\u0442", "\u0448\u043f\u0430\u043a\u043b", "\u0442\u043e\u043b\u044c\u043a\u043e")):
            ai_reply = "\u041c\u043e\u0436\u043d\u043e \u043d\u0430\u0447\u0430\u0442\u044c \u0442\u043e\u043b\u044c\u043a\u043e \u0441\u043e \u0448\u0442\u0443\u043a\u0430\u0442\u0443\u0440\u043a\u0438 \u0438 \u0448\u043f\u0430\u043a\u043b\u0451\u0432\u043a\u0438 (270 \u043c&sup2;). \u0412\u0430\u0436\u043d\u043e \u0434\u043e \u0441\u0442\u0430\u0440\u0442\u0430 \u043e\u0442\u043c\u0435\u0442\u0438\u0442\u044c \u0440\u043e\u0437\u0435\u0442\u043a\u0438, \u0431\u0440\u0430, \u0434\u043e\u043c\u043e\u0444\u043e\u043d \u0438 \u0432\u044b\u0432\u043e\u0434\u044b \u0432\u0430\u043d\u043d\u043e\u0439, \u0447\u0442\u043e\u0431\u044b \u043d\u0435 \u0448\u0442\u0440\u043e\u0431\u0438\u0442\u044c \u0433\u043e\u0442\u043e\u0432\u044b\u0435 \u0441\u0442\u0435\u043d\u044b."
        elif any(w in ql for w in ("\u044d\u043b\u0435\u043a\u0442\u0440", "\u0440\u043e\u0437\u0435\u0442", "\u0448\u0442\u0440\u043e\u0431", "\u0431\u0440\u0430", "\u0434\u043e\u043c\u043e\u0444")):
            ai_reply = "\u042d\u043b\u0435\u043a\u0442\u0440\u0438\u043a\u0430 (45 \u0442\u043e\u0447\u0435\u043a: \u0448\u0442\u0440\u043e\u0431\u044b, \u043f\u043e\u0434\u0440\u043e\u0437\u0435\u0442\u043d\u0438\u043a\u0438, \u0449\u0438\u0442) = 67 320 &#8381; \u0437\u0430 \u0440\u0430\u0431\u043e\u0442\u0443 + 25 704 &#8381; (\u0441\u0432\u0435\u0442, \u0431\u0440\u0430, \u0434\u043e\u043c\u043e\u0444\u043e\u043d). \u0412\u044b\u043f\u043e\u043b\u043d\u044f\u0435\u0442\u0441\u044f \u0414\u041e \u0448\u0442\u0443\u043a\u0430\u0442\u0443\u0440\u043a\u0438."
        elif any(w in ql for w in ("\u043f\u043b\u0438\u0442", "\u0432\u0430\u043d\u043d", "\u0434\u0443\u0448")):
            ai_reply = "\u0412\u0430\u043d\u043d\u0430\u044f + \u0434\u0443\u0448\u0435\u0432\u0430\u044f (37.8 \u043c&sup2;): \u0440\u0430\u0431\u043e\u0442\u0430 \u0441 \u0433\u0438\u0434\u0440\u043e\u0438\u0437\u043e\u043b\u044f\u0446\u0438\u0435\u0439 \u0438 \u043a\u043b\u0435\u0435\u043c C2 = 82 253 &#8381; (\u0444\u0438\u043a\u0441), \u0441\u0430\u043c\u0430 \u043f\u043b\u0438\u0442\u043a\u0430 \u2014 \u043e\u0442 38 707 &#8381; \u043f\u043e \u0447\u0435\u043a\u0430\u043c \u043f\u0430\u0440\u0442\u043d\u0451\u0440\u043e\u0432 \u0441\u043e \u0441\u043a\u0438\u0434\u043a\u043e\u0439 10\u201315%."
        elif any(w in ql for w in ("\u0441\u0442\u0440\u0430\u0445", "\u0433\u0430\u0440\u0430\u043d\u0442", "\u043e\u043f\u043b\u0430\u0442")):
            ai_reply = f"\u041e\u043f\u043b\u0430\u0442\u0430 \u0442\u043e\u043b\u044c\u043a\u043e \u043f\u043e \u0444\u0430\u043a\u0442\u0443 \u043f\u0440\u0438\u0451\u043c\u043a\u0438 \u044d\u0442\u0430\u043f\u043e\u0432 ({s1:,.0f} / {s2:,.0f} / {s3:,.0f} &#8381;), \u0430 10% ({reserve_10:,.0f} &#8381;) \u043e\u0441\u0442\u0430\u0451\u0442\u0441\u044f \u0443 \u0432\u0430\u0441 \u043a\u0430\u043a \u0441\u0442\u0440\u0430\u0445\u043e\u0432\u043a\u0430 \u0434\u043e \u0444\u0438\u043d\u0430\u043b\u044c\u043d\u043e\u0439 \u0441\u0434\u0430\u0447\u0438 + \u0433\u0430\u0440\u0430\u043d\u0442\u0438\u044f 24 \u043c\u0435\u0441."
        else:
            ai_reply = f"\u041f\u043e \u0432\u0430\u0448\u0435\u043c\u0443 \u0437\u0430\u043f\u0440\u043e\u0441\u0443 \u00ab{q_txt}\u00bb: \u043c\u044b \u043c\u043e\u0436\u0435\u043c \u0432\u044b\u043f\u043e\u043b\u043d\u0438\u0442\u044c \u043a\u0430\u043a \u043e\u0442\u0434\u0435\u043b\u044c\u043d\u044b\u0439 \u044d\u0442\u0430\u043f (\u0448\u0442\u0443\u043a\u0430\u0442\u0443\u0440\u043a\u0430/\u0448\u043f\u0430\u043a\u043b\u0451\u0432\u043a\u0430), \u0442\u0430\u043a \u0438 \u043f\u043e\u043b\u043d\u044b\u0439 \u0446\u0438\u043a\u043b \u0441 \u043f\u043e\u0434\u0431\u043e\u0440\u043e\u043c \u043c\u0430\u0442\u0435\u0440\u0438\u0430\u043b\u043e\u0432 \u0443 \u043f\u0430\u0440\u0442\u043d\u0451\u0440\u043e\u0432. \u0412\u0430\u0448 \u0432\u043e\u043f\u0440\u043e\u0441 \u0443\u0436\u0435 \u043f\u0435\u0440\u0435\u0434\u0430\u043d \u043c\u0435\u043d\u0435\u0434\u0436\u0435\u0440\u0443 \u043e\u0431\u044a\u0435\u043a\u0442\u0430!"
    ai_widget = f"""<div style='background:#f8fafc;border:1px solid #cbd5e1;border-radius:12px;padding:12px 14px;margin-bottom:14px;'>
      <form method='get' style='display:flex;gap:8px;'>
        <input type='hidden' name='view' value='kp'>
        <input type='text' name='ask_ai' placeholder='\u0421\u043f\u0440\u043e\u0441\u0438\u0442\u0435 \u0410\u0441\u0441\u0438\u0441\u0442\u0435\u043d\u0442\u0430 \u043f\u043e \u043b\u044e\u0431\u043e\u043c\u0443 \u044d\u0442\u0430\u043f\u0443 (\u0448\u0442\u0443\u043a\u0430\u0442\u0443\u0440\u043a\u0430, \u044d\u043b\u0435\u043a\u0442\u0440\u0438\u043a\u0430, \u043f\u043b\u0438\u0442\u043a\u0430, \u0441\u0442\u0440\u0430\u0445\u043e\u0432\u043a\u0430 10%)...' style='flex:1;padding:8px 12px;border-radius:8px;border:1px solid #cbd5e1;font-size:13px;'>
        <button type='submit' style='padding:8px 16px;border-radius:8px;border:none;background:#0284c7;color:#fff;font-weight:700;font-size:13px;cursor:pointer;'>&#129302; \u0421\u043f\u0440\u043e\u0441\u0438\u0442\u044c \u0410\u0441\u0441\u0438\u0441\u0442\u0435\u043d\u0442\u0430</button>
      </form>
      {f"<div style='margin-top:8px;padding:8px 12px;background:#e0f2fe;border-radius:8px;color:#0369a1;font-size:13px;'><b>&#129302; \u0410\u0441\u0441\u0438\u0441\u0442\u0435\u043d\u0442:</b> {ai_reply}</div>" if ai_reply else ""}
    </div>"""

    last_notes = list(KeyChangeAuditLog.objects.filter(canonical_key=f"CLIENT-{pid}", scope="manager_push").order_by("-id").values_list("new_alias", flat=True)[:2])
    written_badge = ("<div style='margin-top:6px;padding:6px 10px;background:#ecfdf5;border-left:3px solid #10b981;border-radius:6px;color:#065f46;font-size:12px;'><b>&#9997; \u0417\u0430\u0444\u0438\u043a\u0441\u0438\u0440\u043e\u0432\u0430\u043d\u043e \u043e\u0442 \u0437\u0430\u043a\u0430\u0437\u0447\u0438\u043a\u0430:</b> " + " &middot; ".join(last_notes) + "</div>") if last_notes else ""


    msg_only = request.GET.get("client_msg", "").strip()
    if msg_only:
        KeyChangeAuditLog.objects.create(action="CLIENT_OWN_MESSAGE", canonical_key=f"CLIENT-{pid}", old_alias="MSG", new_alias=msg_only[:140], scope="manager_push")
    own_msgs = list(KeyChangeAuditLog.objects.filter(canonical_key=f"CLIENT-{pid}", action="CLIENT_OWN_MESSAGE").order_by("-id").values_list("new_alias", flat=True)[:3])
    if not own_msgs:
        own_msgs = ["\u0428\u0442\u0443\u043a\u0430\u0442\u0443\u0440\u043a\u0430 \u043f\u043e \u043f\u043b\u0430\u043d\u0443 270 \u043c&sup2; (\u043f\u043e\u043a\u0430 \u0440\u0430\u0441\u0441\u043c\u0430\u0442\u0440\u0438\u0432\u0430\u044e \u0448\u0442\u0443\u043a\u0430\u0442\u0443\u0440\u043a\u0443 \u0438 \u0448\u043f\u0430\u043a\u043b\u0451\u0432\u043a\u0443)"]
    client_msg_card = f"""<div style='background:#ecfdf5;border:1px solid #6ee7b7;border-radius:12px;padding:12px 16px;margin-bottom:14px;'>
      <div style='font-size:12px;font-weight:800;color:#047857;margin-bottom:4px;'>&#9997; \u0421\u043e\u043e\u0431\u0449\u0435\u043d\u0438\u0435 \u0438 \u043f\u043e\u0436\u0435\u043b\u0430\u043d\u0438\u044f \u0437\u0430\u043a\u0430\u0437\u0447\u0438\u043a\u0430:</div>
      <div style='font-size:14px;font-weight:700;color:#064e3b;margin-bottom:8px;'>{' &middot; '.join(own_msgs)}</div>
      <form method='get' style='display:flex;gap:6px;'>
        <input type='hidden' name='view' value='kp'>
        <input type='text' name='client_msg' placeholder='\u0414\u043e\u043f\u0438\u0441\u0430\u0442\u044c \u0441\u043e\u043e\u0431\u0449\u0435\u043d\u0438\u0435 \u0437\u0430\u043a\u0430\u0437\u0447\u0438\u043a\u0430...' style='flex:1;padding:6px 10px;border-radius:8px;border:1px solid #a7f3d0;background:#fff;font-size:12px;'>
        <button type='submit' style='padding:6px 12px;border-radius:8px;border:none;background:#059669;color:#fff;font-weight:700;font-size:12px;cursor:pointer;'>\u0421\u043e\u0445\u0440\u0430\u043d\u0438\u0442\u044c</button>
      </form>
    </div>"""
    left_drawer = """"""

    if request.GET.get("view") == "kp":
        return HttpResponse(f"""<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>\u041a\u041f &middot; {cname}</title><style>
@media print {{
  @page {{ size: A4 portrait; margin: 8mm; }}
  body {{ background: #fff !important; padding: 0 !important; zoom: 0.62; }}
  tr {{ break-inside: avoid; page-break-inside: avoid; }}
  td, th {{ padding: 5px 7px !important; }}
  button, a {{ display: none !important; }}
}}
</style></head>
        <body style='background:#f8fafc;color:#0f172a;font-family:system-ui;padding:24px;'>
          <div style='max-width:860px;margin:auto;background:#fff;border:1px solid #e2e8f0;border-radius:16px;padding:28px;'>
            <div style='display:flex;justify-content:space-between;align-items:flex-start;border-bottom:2px solid #0f172a;padding-bottom:14px;margin-bottom:18px;flex-wrap:wrap;gap:12px;'>
              <div><div style='font-size:12px;color:#0284c7;font-weight:800;'>\u041a\u041e\u041c\u041c\u0415\u0420\u0427\u0415\u0421\u041a\u041e\u0415 \u041f\u0420\u0415\u0414\u041b\u041e\u0416\u0415\u041d\u0418\u0415</div><h1 style='margin:4px 0;font-size:24px;'>{cname}</h1><div style='font-size:13px;color:#475569;'>\u041f\u043e\u043b: <b>90 \u043c&sup2;</b> &middot; \u0421\u0442\u0435\u043d\u044b: <b>270 \u043c&sup2;</b> &middot; \u0421\u0440\u043e\u043a: <b>~28 \u0440\u0430\u0431. \u0434\u043d\u0435\u0439</b></div></div>
              <div style='text-align:right;'><div style='font-size:12px;color:#64748b;'>\u0418\u0442\u043e\u0433\u043e:</div><div style='font-size:26px;font-weight:900;color:#059669;'>{final_total:,.0f} &#8381;</div><div style='margin-top:6px;'><button type='button' onclick='window.print()' style='padding:6px 12px;border-radius:8px;border:none;background:#0284c7;color:#fff;font-weight:700;font-size:12px;cursor:pointer;'>&#128424; PDF</button> <a href='?' style='padding:6px 12px;border-radius:8px;border:1px solid #cbd5e1;color:#334155;text-decoration:none;font-size:12px;font-weight:700;'>&larr; \u0412 \u043a\u0430\u0431\u0438\u043d\u0435\u0442</a></div></div>
            </div>
            <div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px;margin-bottom:18px;font-size:13px;'>
              <div style='background:#f8fafc;border:1px solid #e2e8f0;border-radius:12px;padding:12px;'><b>1. \u041c\u0430\u0442\u0435\u0440\u0438\u0430\u043b\u044b</b><br>\u041f\u043e\u043b: {LABELS[st['FLOOR']]}<br>\u041f\u043b\u0438\u0442\u043a\u0430: {LABELS[st['TILE']]}<br>\u0421\u0442\u0435\u043d\u044b/\u043e\u043a\u043d\u0430: {LABELS[st['WALL']]} / {LABELS[st['SILL']]}</div>
              <div style='background:#f8fafc;border:1px solid #e2e8f0;border-radius:12px;padding:12px;'><b>2. \u0414\u043e\u0441\u0442\u0430\u0432\u043a\u0430 \u0438 \u043e\u043f\u043b\u0430\u0442\u0430</b><br>{LABELS[st['LOGISTICS']]}<br>{LABELS[st['PARTNER']]}</div>
              <div style='background:#fffbeb;border:1px solid #fde68a;border-radius:12px;padding:12px;'><b>3. \u041f\u043e\u044d\u0442\u0430\u043f\u043d\u043e + \u0421\u0442\u0440\u0430\u0445\u043e\u0432\u043a\u0430 10%</b><br>\u042d\u0442\u0430\u043f\u044b: {s1:,.0f} / {s2:,.0f} / {s3:,.0f} &#8381;<br>\u0420\u0435\u0437\u0435\u0440\u0432 10%: <b>{reserve_10:,.0f} &#8381;</b> &middot; \u0413\u0430\u0440\u0430\u043d\u0442\u0438\u044f <b>24 \u043c\u0435\u0441.</b></div>
            </div>
            <details style='background:#f0f9ff;border:1px solid #bae6fd;border-radius:12px;padding:10px 14px;margin-bottom:14px;font-size:12px;'><summary style='cursor:pointer;font-weight:800;color:#0369a1;font-size:13px;'>&#128203; \u0423\u0442\u043e\u0447\u043d\u0435\u043d\u0438\u044f \u043f\u0435\u0440\u0435\u0434 \u0441\u0442\u0430\u0440\u0442\u043e\u043c (\u043d\u0430\u0436\u043c\u0438\u0442\u0435, \u0447\u0442\u043e\u0431\u044b \u0440\u0430\u0437\u0432\u0435\u0440\u043d\u0443\u0442\u044c \u0432\u043e\u043f\u0440\u043e\u0441\u044b)</summary>
  <b style='color:#0369a1;font-size:13px;'>&#128203; \u0412\u043e\u043f\u0440\u043e\u0441\u044b \u0437\u0430\u043a\u0430\u0437\u0447\u0438\u043a\u0443 \u043f\u0435\u0440\u0435\u0434 \u0441\u0442\u0430\u0440\u0442\u043e\u043c (\u043d\u0430\u0436\u043c\u0438\u0442\u0435 \u0432\u0430\u0448 \u0432\u0430\u0440\u0438\u0430\u043d\u0442 &rarr; \u0443\u0432\u0435\u0434\u043e\u043c\u043b\u0435\u043d\u0438\u0435 \u043c\u0430\u0441\u0442\u0435\u0440\u0443):</b>
  <div style='margin-top:6px;display:flex;flex-wrap:wrap;gap:6px;'>
    <a href='?view=kp&kp_q=%D0%91%D0%B5%D1%80%D1%83%20%D1%82%D0%BE%D0%BB%D1%8C%D0%BA%D0%BE%20%D1%88%D1%82%D1%83%D0%BA%D0%B0%D1%82%D1%83%D1%80%D0%BA%D1%83%20%D0%B8%20%D1%88%D0%BF%D0%B0%D0%BA%D0%BB%D1%91%D0%B2%D0%BA%D1%83' style='padding:5px 10px;border-radius:8px;background:#fff;border:1px solid #0284c7;color:#0369a1;text-decoration:none;font-weight:700;'>1. \u041f\u043e\u043a\u0430 \u0442\u043e\u043b\u044c\u043a\u043e \u0448\u0442\u0443\u043a\u0430\u0442\u0443\u0440\u043a\u0430 + \u0448\u043f\u0430\u043a\u043b\u0451\u0432\u043a\u0430</a>
    <a href='?view=kp&kp_q=%D0%AD%D0%BB%D0%B5%D0%BA%D1%82%D1%80%D0%B8%D0%BA%D0%B0%20%D0%B8%20%D0%BF%D0%BE%D0%B4%D1%80%D0%BE%D0%B7%D0%B5%D1%82%D0%BD%D0%B8%D0%BA%D0%B8%20%D0%BD%D1%83%D0%B6%D0%BD%D1%8B%20%D0%94%D0%9E%20%D1%88%D1%82%D1%83%D0%BA%D0%B0%D1%82%D1%83%D1%80%D0%BA%D0%B8' style='padding:5px 10px;border-radius:8px;background:#fff;border:1px solid #0284c7;color:#0369a1;text-decoration:none;font-weight:700;'>2. \u0420\u043e\u0437\u0435\u0442\u043a\u0438/\u0431\u0440\u0430/\u0434\u043e\u043c\u043e\u0444\u043e\u043d \u0414\u041e \u0448\u0442\u0443\u043a\u0430\u0442\u0443\u0440\u043a\u0438</a>
    <a href='?view=kp&kp_q=%D0%9D%D1%83%D0%B6%D0%BD%D0%B0%20%D1%80%D0%B0%D0%B7%D0%B2%D0%BE%D0%B4%D0%BA%D0%B0%20%D0%B2%D0%B0%D0%BD%D0%BD%D0%BE%D0%B9%20%D0%B8%20%D0%BA%D0%B0%D0%BD%D0%B0%D0%BB%D0%B8%D0%B7%D0%B0%D1%86%D0%B8%D0%B8' style='padding:5px 10px;border-radius:8px;background:#fff;border:1px solid #0284c7;color:#0369a1;text-decoration:none;font-weight:700;'>3. \u0421\u0430\u043d\u0442\u0435\u0445\u043d\u0438\u043a\u0430/\u043a\u0430\u043d\u0430\u043b\u0438\u0437\u0430\u0446\u0438\u044f \u0432\u0430\u043d\u043d\u043e\u0439</a>
    <a href='?view=kp&kp_q=%D0%A3%D1%80%D0%BE%D0%B2%D0%B5%D0%BD%D1%8C%20%D0%BF%D0%BE%D0%BB%D0%B0%20%D0%B8%20%D0%BF%D0%BE%D1%82%D0%BE%D0%BB%D0%BA%D0%B8%20%D0%BD%D1%83%D0%B6%D0%BD%D0%BE%20%D1%81%D0%BE%D0%B3%D0%BB%D0%B0%D1%81%D0%BE%D0%B2%D0%B0%D1%82%D1%8C' style='padding:5px 10px;border-radius:8px;background:#fff;border:1px solid #0284c7;color:#0369a1;text-decoration:none;font-weight:700;'>4. \u041e\u0442\u0431\u0438\u0442\u044c \u0443\u0440\u043e\u0432\u0435\u043d\u044c \u043f\u043e\u043b\u0430 \u0438 \u043f\u043e\u0442\u043e\u043b\u043a\u043e\u0432</a>
  </div>
</div><table style='width:100%;border-collapse:collapse;font-size:13px;margin-bottom:18px;'><thead><tr style='background:#f1f5f9;text-align:left;'><th style='padding:9px;'>\u0423\u0437\u0435\u043b</th><th style='padding:9px;'>\u0420\u0430\u0431\u043e\u0442\u044b \u0438 \u043c\u0430\u0442\u0435\u0440\u0438\u0430\u043b\u044b</th><th style='padding:9px;text-align:right;'>\u041e\u0431\u044a\u0451\u043c</th><th style='padding:9px;text-align:right;'>\u0420\u0430\u0431\u043e\u0442\u0430 (\u0444\u0438\u043a\u0441)</th><th style='padding:9px;text-align:right;'>\u0427\u0438\u0441\u0442\u043e\u0432\u043e\u0439 \u043c\u0430\u0442\u0435\u0440\u0438\u0430\u043b</th></tr></thead><tbody>{rows_html}</tbody></table>
            <div style='text-align:right;'><a href='?approve=1' style='padding:10px 20px;border-radius:10px;background:#10b981;color:#fff;font-weight:800;text-decoration:none;'>&#9989; \u0421\u043e\u0433\u043b\u0430\u0441\u043e\u0432\u0430\u0442\u044c \u041a\u041f</a></div>
          </div>
        <div id='pPrevModal' style='display:none;position:fixed;inset:0;background:rgba(15,23,42,.55);z-index:9999;align-items:center;justify-content:center;padding:16px;'>
  <div style='background:#fff;border-radius:16px;padding:20px;max-width:460px;width:100%;box-shadow:0 10px 30px rgba(15,23,42,.2);font-family:system-ui;'>
    <div style='display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #e2e8f0;padding-bottom:8px;'>
      <b style='color:#0284c7;font-size:14px;'>&#127978; \u0412\u0438\u0442\u0440\u0438\u043d\u0430 \u043f\u0430\u0440\u0442\u043d\u0451\u0440\u043e\u0432 (\u0441\u043a\u0438\u0434\u043a\u0430 \u0434\u043b\u044f \u043a\u043b\u0438\u0435\u043d\u0442\u0430 10&ndash;15%)</b>
      <button type='button' onclick="document.getElementById('pPrevModal').style.display='none'" style='background:none;border:none;font-size:20px;cursor:pointer;color:#64748b;'>&times;</button>
    </div>
    <h3 id='pPrevTitle' style='margin:10px 0 8px;font-size:16px;color:#0f172a;'></h3>
    <div id='pPrevBody' style='font-size:13px;color:#334155;line-height:1.6;'></div>
    <div style='margin-top:14px;padding:10px;background:#f0f9ff;border-radius:10px;font-size:12px;color:#0369a1;'>&#128161; \u041f\u043e\u0441\u043b\u0435 \u043d\u0430\u0436\u0430\u0442\u0438\u044f <b>\u00ab\u0421\u043e\u0433\u043b\u0430\u0441\u043e\u0432\u0430\u0442\u044c \u041a\u041f\u00bb</b> \u043c\u0435\u043d\u0435\u0434\u0436\u0435\u0440 \u0437\u0430\u043a\u0440\u0435\u043f\u0438\u0442 \u043e\u043f\u0442\u043e\u0432\u0443\u044e \u0446\u0435\u043d\u0443 \u0443 \u043f\u0430\u0440\u0442\u043d\u0451\u0440\u043e\u0432 \u0438 \u0437\u0430\u043f\u0443\u0441\u0442\u0438\u0442 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0443.</div>
  </div>
</div>
<script>
function openPartnerPreview(zone, baseRub) {{
  document.getElementById('pPrevTitle').textContent = zone;
  document.getElementById('pPrevBody').innerHTML =
    '<div>&bull; <b>\u0412\u0430\u0440\u0438\u0430\u043d\u0442 \u0421\u0442\u0430\u043d\u0434\u0430\u0440\u0442:</b> ~' + baseRub.toLocaleString() + ' &#8381; (\u0441\u043a\u0438\u0434\u043a\u0430 10% \u043e\u0442 \u0440\u043e\u0437\u043d\u0438\u0446\u044b)</div>' +
    '<div>&bull; <b>\u0412\u0430\u0440\u0438\u0430\u043d\u0442 \u041e\u043f\u0442\u0438\u043c\u0430:</b> ~' + Math.round(baseRub*1.25).toLocaleString() + ' &#8381; (\u0441\u043a\u0438\u0434\u043a\u0430 12% + \u0432 \u043d\u0430\u043b\u0438\u0447\u0438\u0438)</div>' +
    '<div>&bull; <b>\u0412\u0430\u0440\u0438\u0430\u043d\u0442 \u041f\u0440\u0435\u043c\u0438\u0443\u043c:</b> ~' + Math.round(baseRub*1.65).toLocaleString() + ' &#8381; (\u0441\u043a\u0438\u0434\u043a\u0430 15% + \u043f\u0440\u0438\u043e\u0440\u0438\u0442\u0435\u0442 \u043e\u0442\u0433\u0440\u0443\u0437\u043a\u0438)</div>';
  document.getElementById('pPrevModal').style.display = 'flex';
}}
</script><script>function filterRoom(kw){{document.querySelectorAll('tbody tr').forEach(r=>{{r.style.display=(!kw||r.textContent.indexOf(kw)!==-1)?'':'none';}});}}</script></body></html>""")

    def btn(param, code, cur):
        active = (code == cur)
        return f"<a href='?{param}={code}' style='display:inline-block;margin:3px 4px;padding:7px 13px;border-radius:10px;background:{'#0284c7' if active else '#f1f5f9'};color:{'#fff' if active else '#1e293b'};border:{'2px solid #0284c7' if active else '1px solid #cbd5e1'};text-decoration:none;font-weight:700;font-size:13px;'>{LABELS[code]}</a>"

    banner = f"<div style='background:#ecfdf5;border:1px solid #10b981;color:#065f46;padding:12px;border-radius:12px;margin-bottom:14px;font-weight:700;'>{notice}</div>" if notice else ""
    return HttpResponse(f"""<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>\u041a\u0430\u0431\u0438\u043d\u0435\u0442 &middot; {cname}</title><style>
@media print {{
  @page {{ size: A4 portrait; margin: 8mm; }}
  body {{ background: #fff !important; padding: 0 !important; zoom: 0.62; }}
  tr {{ break-inside: avoid; page-break-inside: avoid; }}
  td, th {{ padding: 5px 7px !important; }}
  button, a {{ display: none !important; }}
}}
</style></head>
    <body style='background:#f1f5f9;color:#0f172a;font-family:system-ui;margin:0;padding:18px;'>
      <div style='max-width:980px;margin:auto;'>
        <div style='background:#fff;border:1px solid #e2e8f0;border-radius:18px;padding:18px;margin-bottom:14px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:12px;'>
          <div><span style='background:#e0f2fe;color:#0284c7;padding:4px 12px;border-radius:999px;font-size:12px;font-weight:800;'>&#127968; \u041a\u0410\u0411\u0418\u041d\u0415\u0422 \u0417\u0410\u041a\u0410\u0417\u0427\u0418\u041a\u0410</span><h1 style='margin:6px 0 2px;font-size:22px;'>{cname}</h1><div style='font-size:13px;color:#64748b;'>\u041f\u043e\u043b: <b>90 \u043c&sup2;</b> &middot; \u0421\u0442\u0435\u043d\u044b: <b>270 \u043c&sup2;</b> &middot; \u0421\u0440\u043e\u043a: <b>~28 \u0440\u0430\u0431. \u0434\u043d\u0435\u0439</b></div></div>
          <div style='background:#f8fafc;border:1px solid #cbd5e1;border-radius:14px;padding:8px 12px;text-align:center;'>
  <div style='font-size:10px;font-weight:800;color:#0284c7;margin-bottom:4px;'>__turtle \u0427\u0415\u0420\u0422\u0401\u0416 \u0420\u042b\u0411\u041a\u0418\u041d\u0410 (\u041c 1:100) &middot; 270 \u043c&sup2; \u0448\u0442\u0443\u043a\u0430\u0442\u0443\u0440\u043a\u0438</div>
  <svg width='250' height='152' viewBox='0 0 260 162'>
    <!-- ??????? ??????? ?????? ???? -->
    <rect x='12' y='8' width='236' height='122' fill='#fff' stroke='#0f172a' stroke-width='3'/>
    <!-- ??????? ????? ??????? ??????? (48% ??????, 58% ??????) -->
    <rect onclick="filterRoom('\u0421\u0442\u0435\u043d\u044b')" style='cursor:pointer' x='14' y='10' width='112' height='72' fill='#e0f2fe' stroke='#334155' stroke-width='1.5'/>
    <text x='36' y='49' fill='#0369a1' font-size='9' font-weight='bold'>\u0413\u043e\u0441\u0442\u0438\u043d\u0430\u044f</text>
    <!-- ??????? ?????? ??????? + ?????????? ???? ? ?????? ??????? ???? -->
    <rect onclick="filterRoom('\u0421\u0442\u0435\u043d\u044b')" style='cursor:pointer' x='126' y='10' width='120' height='56' fill='#f1f5f9' stroke='#334155' stroke-width='1.5'/>
    <text x='144' y='44' fill='#1e293b' font-size='8.5' font-weight='bold'>\u0421\u043f\u0430\u043b\u044c\u043d\u044f 1</text>
    <rect x='194' y='10' width='52' height='22' fill='#fef3c7' stroke='#d97706' stroke-width='1.4'/>
    <text x='202' y='24' fill='#b45309' font-size='7.5' font-weight='bold'>\u041d\u0438\u0448\u0430</text>
    <circle cx='252' cy='26' r='3.5' fill='#f59e0b'/>
    <!-- ?????? ????? ????: ???????? + ????? ??????? (?????? ????? ?????) -->
    <rect onclick="filterRoom('')" style='cursor:pointer' x='14' y='82' width='88' height='46' fill='#f8fafc' stroke='#334155' stroke-width='1.5'/>
    <text x='22' y='102' fill='#475569' font-size='8'>\u041f\u0440\u0438\u0445\u043e\u0436\u0430\u044f</text>
    <rect onclick="filterRoom('\u0412\u0430\u043d\u043d\u0430\u044f')" style='cursor:pointer' x='58' y='102' width='44' height='26' fill='#fef3c7' stroke='#d97706' stroke-width='1.6'/>
    <text x='63' y='118' fill='#b45309' font-size='7.5' font-weight='bold'>\u0421/\u0423</text>
    <circle cx='80' cy='122' r='3.5' fill='#f59e0b'/>
    <!-- ?????? ??????????? ????? ??????? -->
    <rect onclick="filterRoom('')" style='cursor:pointer' x='102' y='66' width='54' height='62' fill='#f1f5f9' stroke='#334155' stroke-width='1.5'/>
    <text x='110' y='100' fill='#334155' font-size='8'>\u0425\u043e\u043b\u043b</text>
    <!-- ?????? ?????? ??????? (?????-????????) -->
    <rect onclick="filterRoom('')" style='cursor:pointer' x='156' y='66' width='90' height='62' fill='#ecfdf5' stroke='#334155' stroke-width='1.5'/>
    <text x='172' y='100' fill='#047857' font-size='8.5' font-weight='bold'>\u041a\u0443\u0445\u043d\u044f</text>
    <!-- ???? ?? ????????? (??? ?? ???????) -->
    <line x1='52' y1='8' x2='86' y2='8' stroke='#0284c7' stroke-width='4.5'/>
    <line x1='148' y1='8' x2='180' y2='8' stroke='#0284c7' stroke-width='4.5'/>
    <line x1='12' y1='32' x2='12' y2='60' stroke='#0284c7' stroke-width='4.5'/>
    <line x1='248' y1='38' x2='248' y2='60' stroke='#0284c7' stroke-width='4.5'/>
    <line x1='248' y1='86' x2='248' y2='112' stroke='#0284c7' stroke-width='4.5'/>
    <line x1='182' y1='130' x2='218' y2='130' stroke='#0284c7' stroke-width='4.5'/>
    <line x1='30' y1='130' x2='52' y2='130' stroke='#0284c7' stroke-width='4.5'/>
    <!-- ???????? ??????????? ????? (??? ?? ???? ???????) -->
    <line x1='14' y1='144' x2='30' y2='144' stroke='#0f172a' stroke-width='3'/><text x='34' y='147' fill='#475569' font-size='7.5'>\u041d\u0435\u0441\u0443\u0449\u0438\u0435</text>
    <line x1='90' y1='144' x2='106' y2='144' stroke='#0284c7' stroke-width='3'/><text x='110' y='147' fill='#475569' font-size='7.5'>\u041e\u043a\u043d\u0430/\u0434\u0432\u0435\u0440\u0438</text>
    <line x1='170' y1='144' x2='186' y2='144' stroke='#64748b' stroke-width='1.5'/><text x='190' y='147' fill='#475569' font-size='7.5'>\u041f\u0435\u0440\u0435\u0433\u043e\u0440\u043e\u0434\u043a\u0438</text>
  </svg>
  <div style='margin-top:4px;'><button type='button' onclick='window.print()' style='padding:4px 9px;border-radius:6px;border:none;background:#0284c7;color:#fff;font-size:11px;font-weight:700;cursor:pointer;'>&#128424; PDF</button> <a href='?export=dxf' style='padding:4px 9px;border-radius:6px;border:1px solid #10b981;background:#ecfdf5;color:#047857;font-size:11px;font-weight:700;text-decoration:none;'>&#128208; AutoCAD .dxf</a></div>
</div><div style='text-align:right;background:#ecfdf5;padding:12px 16px;border-radius:14px;border:1px solid #a7f3d0;'><div style='font-size:12px;color:#047857;font-weight:700;'>\u0418\u0442\u043e\u0433\u043e:</div><div style='font-size:24px;font-weight:900;color:#059669;'>{final_total:,.0f} &#8381;</div><a href='?view=kp' style='display:inline-block;margin-top:6px;padding:5px 12px;border-radius:8px;background:#0284c7;color:#fff;text-decoration:none;font-size:12px;font-weight:700;'>&#128196; \u041f\u0440\u0435\u0437\u0435\u043d\u0442\u0430\u0446\u0438\u044f / \u041a\u041f</a></div>
        </div>
        {banner}
        <div style='background:#fff;border:1px solid #e2e8f0;border-radius:18px;padding:18px;margin-bottom:14px;'>
          <div style='margin-bottom:6px;font-size:13px;'><b>\u041f\u043e\u043b\u044b:</b> {btn('floor','SPC',st['FLOOR'])}{btn('floor','Parquet',st['FLOOR'])}{btn('floor','Laminate33',st['FLOOR'])}</div>
          <div style='margin-bottom:6px;font-size:13px;'><b>\u0412\u0430\u043d\u043d\u0430\u044f + \u0434\u0443\u0448\u0435\u0432\u0430\u044f:</b> {btn('tile','Tile60x60',st['TILE'])}{btn('tile','Tile120x60',st['TILE'])}{btn('tile','Mosaic',st['TILE'])}</div>
          <div style='margin-bottom:6px;font-size:13px;'><b>\u0421\u0442\u0435\u043d\u044b \u0438 \u043e\u043a\u043d\u0430:</b> {btn('wall','Flizelin',st['WALL'])}{btn('wall','Paintable',st['WALL'])}{btn('sill','Danke_Moeller',st['SILL'])}</div>
          <div style='margin-bottom:6px;font-size:13px;'><b>\u0414\u043e\u0441\u0442\u0430\u0432\u043a\u0430:</b> {btn('logistics','Manipulator',st['LOGISTICS'])}{btn('logistics','Staged_Delivery',st['LOGISTICS'])}{btn('logistics','Pickup',st['LOGISTICS'])}</div>
          <div style='font-size:13px;'><b>\u041e\u043f\u043b\u0430\u0442\u0430:</b> {btn('partner','Step_Pay',st['PARTNER'])}{btn('partner','Official_Contract',st['PARTNER'])}{btn('partner','Direct_Receipts',st['PARTNER'])}</div>
        </div>
        <div style='background:#ecfdf5;border:1px solid #10b981;border-radius:14px;padding:12px 16px;margin-bottom:14px;font-size:13px;color:#065f46;'>&#129428; <b>\u0421\u0438\u043d\u0445\u0440\u043e\u043d\u0438\u0437\u0430\u0446\u0438\u044f \u0441\u043e \u0441\u0442\u0440\u043e\u0439\u043a\u043e\u0439 (\u0401\u0436\u0438\u043a + \u0421\u043e\u043a\u043e\u043b):</b> {prorab_badge} &middot; </div>
        <div style='background:#fff;border:1px solid #e2e8f0;border-radius:18px;padding:18px;margin-bottom:14px;'>
          <h3 style='margin:0 0 8px;font-size:15px;'>&#128737; \u041f\u043e\u044d\u0442\u0430\u043f\u043d\u043e + \u0421\u0442\u0440\u0430\u0445\u043e\u0432\u043a\u0430 10% (\u0420\u0435\u0437\u0435\u0440\u0432: {reserve_10:,.0f} &#8381;)</h3>
          <div style='font-size:13px;'>\u042d\u0442\u0430\u043f 1 (35%): <b>{s1:,.0f} &#8381;</b> &middot; \u042d\u0442\u0430\u043f 2 (30%): <b>{s2:,.0f} &#8381;</b> &middot; \u042d\u0442\u0430\u043f 3 (25%): <b>{s3:,.0f} &#8381;</b> &middot; \u0413\u0430\u0440\u0430\u043d\u0442\u0438\u044f 10%: <b style='color:#d97706;'>{reserve_10:,.0f} &#8381;</b></div>
        </div>
        <div style='background:#fff;border:1px solid #e2e8f0;border-radius:18px;padding:18px;overflow-x:auto;'>
          <table style='width:100%;border-collapse:collapse;'><thead><tr style='background:#f8fafc;text-align:left;font-size:12px;'><th style='padding:10px;'>\u0423\u0437\u0435\u043b</th><th style='padding:10px;'>\u0420\u0430\u0431\u043e\u0442\u044b \u0438 \u043c\u0430\u0442\u0435\u0440\u0438\u0430\u043b\u044b</th><th style='padding:10px;text-align:right;'>\u041e\u0431\u044a\u0451\u043c</th><th style='padding:10px;text-align:right;'>\u0420\u0430\u0431\u043e\u0442\u0430 (\u0444\u0438\u043a\u0441)</th><th style='padding:10px;text-align:right;'>\u0427\u0438\u0441\u0442\u043e\u0432\u043e\u0439 \u043c\u0430\u0442\u0435\u0440\u0438\u0430\u043b</th></tr></thead><tbody>{rows_html}</tbody></table>
          <div style='margin-top:14px;text-align:right;'><a href='?approve=1' style='padding:11px 22px;border-radius:12px;background:#10b981;color:#fff;font-weight:800;text-decoration:none;font-size:14px;'>&#9989; \u0421\u043e\u0433\u043b\u0430\u0441\u043e\u0432\u0430\u0442\u044c \u0441\u043c\u0435\u0442\u0443</a></div>
        </div>
      </div>
    <div id='pPrevModal' style='display:none;position:fixed;inset:0;background:rgba(15,23,42,.55);z-index:9999;align-items:center;justify-content:center;padding:16px;'>
  <div style='background:#fff;border-radius:16px;padding:20px;max-width:460px;width:100%;box-shadow:0 10px 30px rgba(15,23,42,.2);font-family:system-ui;'>
    <div style='display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #e2e8f0;padding-bottom:8px;'>
      <b style='color:#0284c7;font-size:14px;'>&#127978; \u0412\u0438\u0442\u0440\u0438\u043d\u0430 \u043f\u0430\u0440\u0442\u043d\u0451\u0440\u043e\u0432 (\u0441\u043a\u0438\u0434\u043a\u0430 \u0434\u043b\u044f \u043a\u043b\u0438\u0435\u043d\u0442\u0430 10&ndash;15%)</b>
      <button type='button' onclick="document.getElementById('pPrevModal').style.display='none'" style='background:none;border:none;font-size:20px;cursor:pointer;color:#64748b;'>&times;</button>
    </div>
    <h3 id='pPrevTitle' style='margin:10px 0 8px;font-size:16px;color:#0f172a;'></h3>
    <div id='pPrevBody' style='font-size:13px;color:#334155;line-height:1.6;'></div>
    <div style='margin-top:14px;padding:10px;background:#f0f9ff;border-radius:10px;font-size:12px;color:#0369a1;'>&#128161; \u041f\u043e\u0441\u043b\u0435 \u043d\u0430\u0436\u0430\u0442\u0438\u044f <b>\u00ab\u0421\u043e\u0433\u043b\u0430\u0441\u043e\u0432\u0430\u0442\u044c \u041a\u041f\u00bb</b> \u043c\u0435\u043d\u0435\u0434\u0436\u0435\u0440 \u0437\u0430\u043a\u0440\u0435\u043f\u0438\u0442 \u043e\u043f\u0442\u043e\u0432\u0443\u044e \u0446\u0435\u043d\u0443 \u0443 \u043f\u0430\u0440\u0442\u043d\u0451\u0440\u043e\u0432 \u0438 \u0437\u0430\u043f\u0443\u0441\u0442\u0438\u0442 \u0434\u043e\u0441\u0442\u0430\u0432\u043a\u0443.</div>
  </div>
</div>
<script>
function openPartnerPreview(zone, baseRub) {{
  document.getElementById('pPrevTitle').textContent = zone;
  document.getElementById('pPrevBody').innerHTML =
    '<div>&bull; <b>\u0412\u0430\u0440\u0438\u0430\u043d\u0442 \u0421\u0442\u0430\u043d\u0434\u0430\u0440\u0442:</b> ~' + baseRub.toLocaleString() + ' &#8381; (\u0441\u043a\u0438\u0434\u043a\u0430 10% \u043e\u0442 \u0440\u043e\u0437\u043d\u0438\u0446\u044b)</div>' +
    '<div>&bull; <b>\u0412\u0430\u0440\u0438\u0430\u043d\u0442 \u041e\u043f\u0442\u0438\u043c\u0430:</b> ~' + Math.round(baseRub*1.25).toLocaleString() + ' &#8381; (\u0441\u043a\u0438\u0434\u043a\u0430 12% + \u0432 \u043d\u0430\u043b\u0438\u0447\u0438\u0438)</div>' +
    '<div>&bull; <b>\u0412\u0430\u0440\u0438\u0430\u043d\u0442 \u041f\u0440\u0435\u043c\u0438\u0443\u043c:</b> ~' + Math.round(baseRub*1.65).toLocaleString() + ' &#8381; (\u0441\u043a\u0438\u0434\u043a\u0430 15% + \u043f\u0440\u0438\u043e\u0440\u0438\u0442\u0435\u0442 \u043e\u0442\u0433\u0440\u0443\u0437\u043a\u0438)</div>';
  document.getElementById('pPrevModal').style.display = 'flex';
}}
</script><script>function filterRoom(kw){{document.querySelectorAll('tbody tr').forEach(r=>{{r.style.display=(!kw||r.textContent.indexOf(kw)!==-1)?'':'none';}});}}</script></body></html>""")

