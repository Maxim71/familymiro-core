from django.http import HttpResponse
from storage_control.models import PortalComposerProfile, KeyChangeAuditLog
from storage_control.services.finishing_estimator_yozhik import build_house_finishing_kp

def client_cabinet_view(request, profile_id=None):
    prof = PortalComposerProfile.objects.filter(id=profile_id).first() if profile_id else PortalComposerProfile.objects.order_by("-id").first()
    cname = prof.customer_name if prof else "\u0420\u044b\u0431\u043a\u0438\u043d (\u0427\u0430\u0441\u0442\u043d\u044b\u0439 \u0434\u043e\u043c)"
    pid = getattr(prof, "id", 1)
    notice = ""

    for key, label in (("floor", "\u041f\u043e\u043b"), ("tile", "\u041f\u043b\u0438\u0442\u043a\u0430"), ("wall", "\u041e\u0431\u043e\u0438"), ("sill", "\u041f\u043e\u0434\u043e\u043a\u043e\u043d\u043d\u0438\u043a\u0438")):
        val = request.GET.get(key, "").strip()
        if val:
            KeyChangeAuditLog.objects.create(action="CLIENT_CABINET_CHOICE", canonical_key=f"CLIENT-{pid}", old_alias=key.upper(), new_alias=val[:60], scope="client_cabinet")
            notice = f"&#9989; \u0412\u044b\u0431\u043e\u0440 ({label}: <b>{val}</b>) \u0441\u043e\u0445\u0440\u0430\u043d\u0451\u043d!"

    note = request.GET.get("owner_note", "").strip()
    if note:
        KeyChangeAuditLog.objects.create(action="OWNER_MESSAGE", canonical_key=f"CLIENT-{pid}", old_alias="RYBKIN_MSG", new_alias=note[:80], scope="client_cabinet")
        notice = f"&#128172; \u0421\u043e\u043e\u0431\u0449\u0435\u043d\u0438\u0435 \u043f\u0435\u0440\u0435\u0434\u0430\u043d\u043e \u043c\u0430\u0441\u0442\u0435\u0440\u0443 \u0438 \u0401\u0436\u0438\u043a\u0443: <b>{note}</b>"

    if request.GET.get("export") == "dxf":
        import ezdxf, io
        doc_dxf = ezdxf.new("R2010")
        msp = doc_dxf.modelspace()
        msp.add_lwpolyline([(0, 0), (10000, 0), (10000, 9000), (0, 9000), (0, 0)], dxfattribs={"layer": "WALLS_OUTER"})
        msp.add_line((4500, 0), (4500, 9000), dxfattribs={"layer": "PARTITIONS"})
        msp.add_line((0, 4800), (10000, 4800), dxfattribs={"layer": "PARTITIONS"})
        msp.add_text("HOUSE PLAN 90 m2 | WALLS 270 m2 | FAMILYMIRO CAD", dxfattribs={"height": 250}).set_placement((400, 9300))
        buf = io.StringIO()
        doc_dxf.write(buf)
        resp = HttpResponse(buf.getvalue(), content_type="application/dxf")
        resp["Content-Disposition"] = 'attachment; filename="Plan_90m2_270m2_walls.dxf"'
        return resp

    if request.GET.get("approve") == "1":
        KeyChangeAuditLog.objects.create(action="CLIENT_STAGE_APPROVED", canonical_key=f"CLIENT-{pid}", old_alias="ESTIMATE_90M2", new_alias="APPROVED_BY_OWNER", scope="client_cabinet")
        notice = "&#9989; \u0421\u043c\u0435\u0442\u0430 \u0438 \u043c\u0430\u0442\u0435\u0440\u0438\u0430\u043b\u044b \u0441\u043e\u0433\u043b\u0430\u0441\u043e\u0432\u0430\u043d\u044b \u0417\u0430\u043a\u0430\u0437\u0447\u0438\u043a\u043e\u043c!"

    kp = build_house_finishing_kp(area_m2=90.0, client_name=cname, save_to_db=False)
    rows_html = "".join(
        f"<tr style='border-bottom:1px solid #e2e8f0;'><td style='padding:10px;font-weight:700;'>{r['zone']}</td><td style='padding:10px;font-size:13px;'>{r['work']}<br><small style='color:#64748b;'>{r['material']}</small></td><td style='padding:10px;text-align:right;'>{r['qty']} {r['unit']}</td><td style='padding:10px;text-align:right;font-weight:800;color:#059669;'>{r['sum_rub']:,.0f} &#8381;</td></tr>"
        for r in kp["rows"]
    )
    saved = list(KeyChangeAuditLog.objects.filter(canonical_key=f"CLIENT-{pid}", scope="client_cabinet").order_by("-id").values_list("old_alias", "new_alias")[:6])
    saved_html = " &middot; ".join(f"<b>{k}:</b> {v}" for k, v in saved) or "\u043f\u043e\u043a\u0430 \u043d\u0435 \u0432\u044b\u0431\u0440\u0430\u043d\u043e"


    seq_html = """
    <div style='background:#fff;border:1px solid #e2e8f0;border-radius:18px;padding:18px;margin-bottom:14px;overflow-x:auto;'>
      <div style='display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:8px;margin-bottom:10px;'>
        <h3 style='margin:0;font-size:16px;'>&#129940; 5. \u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0441\u0442\u044c \u0440\u0430\u0431\u043e\u0442, \u0441\u0442\u0430\u0434\u0438\u0438 \u0441\u0434\u0430\u0447\u0438, \u0430\u043a\u0442\u044b \u0433\u0430\u0440\u0430\u043d\u0442\u0438\u0438 \u0438 \u043a\u0430\u0447\u0435\u0441\u0442\u0432\u043e (\u0434\u043b\u044f \u0401\u0436\u0438\u043a\u0430)</h3>
        <span style='background:#e0f2fe;color:#0369a1;padding:4px 10px;border-radius:999px;font-size:12px;font-weight:700;'>\u0413\u0430\u0440\u0430\u043d\u0442\u0438\u044f 24 \u043c\u0435\u0441. + \u041a\u043e\u043d\u0442\u0440\u043e\u043b\u044c \u0401\u0436\u0438\u043a\u0430</span>
      </div>
      <table style='width:100%;border-collapse:collapse;font-size:13px;'>
        <thead>
          <tr style='background:#f8fafc;text-align:left;color:#475569;font-size:12px;'>
            <th style='padding:9px;'>\u0421\u0442\u0430\u0434\u0438\u044f \u0438 \u0442\u0438\u043f \u0440\u0430\u0431\u043e\u0442</th>
            <th style='padding:9px;'>\u041f\u043e\u0441\u043b\u0435\u0434\u043e\u0432\u0430\u0442\u0435\u043b\u044c\u043d\u043e\u0441\u0442\u044c \u0432\u044b\u043f\u043e\u043b\u043d\u0435\u043d\u0438\u044f</th>
            <th style='padding:9px;'>\u0410\u043a\u0442 \u0441\u0434\u0430\u0447\u0438 \u0438 \u0433\u0430\u0440\u0430\u043d\u0442\u0438\u0438</th>
            <th style='padding:9px;'>\u041a\u0430\u0447\u0435\u0441\u0442\u0432\u043e \u043c\u0430\u0442\u0435\u0440\u0438\u0430\u043b\u043e\u0432 (\u0401\u0436\u0438\u043a)</th>
          </tr>
        </thead>
        <tbody>
          <tr style='border-bottom:1px solid #e2e8f0;'>
            <td style='padding:9px;'><b>\u0421\u0442\u0430\u0434\u0438\u044f 1</b><br><span style='color:#0284c7;font-size:11px;'>\u0422\u0438\u043f: \u0427\u0435\u0440\u043d\u043e\u0432\u044b\u0435 \u0438 \u0441\u043a\u0440\u044b\u0442\u044b\u0435</span></td>
            <td style='padding:9px;'>1. \u0413\u0440\u0443\u043d\u0442\u043e\u0432\u043a\u0430 &rarr; 2. \u0428\u043f\u0430\u043a\u043b\u0451\u0432\u043a\u0430 \u0431\u0430\u0437\u0430 &rarr; 3. \u0413\u0438\u0434\u0440\u043e\u0438\u0437\u043e\u043b\u044f\u0446\u0438\u044f \u0441\u0430\u043d\u0443\u0437\u043b\u0430</td>
            <td style='padding:9px;color:#059669;'><b>\u0410\u043a\u0442 \u0441\u043a\u0440\u044b\u0442\u044b\u0445 \u0440\u0430\u0431\u043e\u0442 \u21161</b> + \u0444\u043e\u0442\u043e \u0434\u043e \u0437\u0430\u043a\u0440\u044b\u0442\u0438\u044f</td>
            <td style='padding:9px;color:#475569;'>\u0421\u0440\u043e\u043a \u0433\u043e\u0434\u043d\u043e\u0441\u0442\u0438 \u0441\u043c\u0435\u0441\u0435\u0439, \u0433\u0440\u0443\u043d\u0442 \u0433\u043b\u0443\u0431. \u043f\u0440\u043e\u043d\u0438\u043a\u043d\u043e\u0432\u0435\u043d\u0438\u044f</td>
          </tr>
          <tr style='border-bottom:1px solid #e2e8f0;'>
            <td style='padding:9px;'><b>\u0421\u0442\u0430\u0434\u0438\u044f 2</b><br><span style='color:#0284c7;font-size:11px;'>\u0422\u0438\u043f: \u041f\u043b\u0438\u0442\u043e\u0447\u043d\u044b\u0435 \u0438 \u043e\u043a\u043e\u043d\u043d\u044b\u0435</span></td>
            <td style='padding:9px;'>4. \u041f\u043b\u0438\u0442\u043a\u0430 \u0432\u0430\u043d\u043d\u0430\u044f/\u0434\u0443\u0448\u0435\u0432\u0430\u044f + \u0437\u0430\u0442\u0438\u0440\u043a\u0430 &rarr; 5. \u041e\u0442\u043a\u043e\u0441\u044b \u0438 \u043f\u043e\u0434\u043e\u043a\u043e\u043d\u043d\u0438\u043a\u0438</td>
            <td style='padding:9px;color:#059669;'><b>\u0410\u043a\u0442 \u043f\u0440\u0438\u0451\u043c\u043a\u0438 \u044d\u0442\u0430\u043f\u0430 \u21162</b> (\u0443\u043a\u043b\u043e\u043d \u0442\u0440\u0430\u043f\u0430, \u0443\u0440\u043e\u0432\u0435\u043d\u044c)</td>
            <td style='padding:9px;color:#475569;'>\u041a\u0430\u043b\u0438\u0431\u0440/\u0442\u043e\u043d \u043f\u043b\u0438\u0442\u043a\u0438, \u043a\u043b\u0435\u0439 \u043a\u043b\u0430\u0441\u0441\u0430 C2, \u0447\u0435\u043a\u0438 \u0434\u0438\u043b\u0435\u0440\u0430</td>
          </tr>
          <tr style='border-bottom:1px solid #e2e8f0;'>
            <td style='padding:9px;'><b>\u0421\u0442\u0430\u0434\u0438\u044f 3</b><br><span style='color:#0284c7;font-size:11px;'>\u0422\u0438\u043f: \u0427\u0438\u0441\u0442\u043e\u0432\u0430\u044f \u043e\u0442\u0434\u0435\u043b\u043a\u0430</span></td>
            <td style='padding:9px;'>6. \u0424\u0438\u043d\u0438\u0448\u043d\u0430\u044f \u0448\u043f\u0430\u043a\u043b\u0451\u0432\u043a\u0430 \u0438 \u043e\u0431\u043e\u0438 &rarr; 7. \u041f\u043e\u043b (SPC/\u043f\u0430\u0440\u043a\u0435\u0442) \u0438 \u0434\u0432\u0435\u0440\u0438</td>
            <td style='padding:9px;color:#059669;'><b>\u0410\u043a\u0442 \u0447\u0438\u0441\u0442\u043e\u0432\u043e\u0439 \u043e\u0442\u0434\u0435\u043b\u043a\u0438 \u21163</b> (\u043e\u0441\u043c\u043e\u0442\u0440 \u043f\u0440\u0438 \u0441\u0432\u0435\u0442\u0435)</td>
            <td style='padding:9px;color:#475569;'>\u041e\u0434\u043d\u0430 \u043f\u0430\u0440\u0442\u0438\u044f \u043e\u0431\u043e\u0435\u0432, \u0437\u0430\u043c\u043a\u0438 \u043b\u0430\u043c\u0435\u043b\u0435\u0439, \u0441\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442\u044b</td>
          </tr>
          <tr style='background:#fffbeb;'>
            <td style='padding:9px;'><b>\u0421\u0442\u0430\u0434\u0438\u044f 4</b><br><span style='color:#b45309;font-size:11px;'>\u0422\u0438\u043f: \u0421\u0434\u0430\u0447\u0430 \u0438 \u0413\u0430\u0440\u0430\u043d\u0442\u0438\u044f</span></td>
            <td style='padding:9px;'>8. \u041f\u0440\u043e\u0432\u0435\u0440\u043a\u0430 \u0432\u0441\u0435\u0445 \u0443\u0437\u043b\u043e\u0432 &rarr; 9. \u0412\u044b\u043f\u043b\u0430\u0442\u0430 <b>10% \u0441\u0442\u0440\u0430\u0445\u043e\u0432\u043a\u0438</b></td>
            <td style='padding:9px;color:#b45309;'><b>\u0418\u0442\u043e\u0433\u043e\u0432\u044b\u0439 \u0410\u043a\u0442 + \u0413\u0430\u0440\u0430\u043d\u0442\u0438\u0439\u043d\u044b\u0439 \u0441\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 24 \u043c\u0435\u0441.</b></td>
            <td style='padding:9px;color:#92400e;'>\u0426\u0438\u0444\u0440\u043e\u0432\u043e\u0439 \u043f\u0430\u0441\u043f\u043e\u0440\u0442 \u043c\u0430\u0442\u0435\u0440\u0438\u0430\u043b\u043e\u0432 \u0438 \u0447\u0435\u043a\u043e\u0432 \u0432 \u0430\u0440\u0445\u0438\u0432\u0435 \u0401\u0436\u0438\u043a\u0430</td>
          </tr>
        </tbody>
      </table>
    </div>"""

    banner = f"<div style='background:#ecfdf5;border:1px solid #10b981;color:#065f46;padding:12px;border-radius:12px;margin-bottom:14px;font-weight:700;'>{notice}</div>" if notice else ""

    html = f"""<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>\u041a\u0430\u0431\u0438\u043d\u0435\u0442 &middot; {cname}</title></head>
    <body style='background:#f8fafc;color:#0f172a;font-family:system-ui;margin:0;padding:18px;'>
      <div style='max-width:960px;margin:auto;'>
        <div style='background:#fff;border:1px solid #e2e8f0;border-radius:16px;padding:18px;margin-bottom:14px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;'>
          <div><span style='background:#e0f2fe;color:#0284c7;padding:4px 10px;border-radius:999px;font-size:12px;font-weight:700;'>&#127968; \u041b\u0418\u0427\u041d\u042b\u0419 \u041a\u0410\u0411\u0418\u041d\u0415\u0422</span><h1 style='margin:6px 0 2px;font-size:22px;'>{cname}</h1><div style='font-size:13px;color:#64748b;'>\u041e\u0442\u0434\u0435\u043b\u043a\u0430 &middot; <b>90 \u043c&sup2;</b> &middot; \u0401\u0436\u0438\u043a</div></div>
          <div style='text-align:right;'><div style='font-size:12px;color:#64748b;'>\u0411\u044e\u0434\u0436\u0435\u0442:</div><div style='font-size:24px;font-weight:900;color:#059669;'>{kp['total_rub']:,.0f} &#8381;</div></div>
        </div>
        {banner}
        <div style='background:#fff;border:1px solid #e2e8f0;border-radius:16px;padding:18px;margin-bottom:14px;'>
          <h3 style='margin:0 0 8px;font-size:16px;'>1. \u0412\u044b\u0431\u043e\u0440 \u043c\u0430\u0442\u0435\u0440\u0438\u0430\u043b\u043e\u0432:</h3>
          <div style='font-size:12px;color:#0284c7;margin-bottom:10px;'>\u041e\u0442\u043c\u0435\u0447\u0435\u043d\u043e: {saved_html}</div>
          <div style='margin-bottom:8px;font-size:13px;'><b>\u041f\u043e\u043b\u044b:</b>
            <a href='?floor=SPC' style='margin:0 4px;padding:5px 11px;border-radius:8px;background:#e0f2fe;color:#0369a1;text-decoration:none;font-weight:700;'>\u041a\u0432\u0430\u0440\u0446\u0432\u0438\u043d\u0438\u043b SPC</a>
            <a href='?floor=Parquet' style='margin:0 4px;padding:5px 11px;border-radius:8px;background:#fef3c7;color:#b45309;text-decoration:none;font-weight:700;'>\u041f\u0430\u0440\u043a\u0435\u0442\u043d\u0430\u044f \u0434\u043e\u0441\u043a\u0430</a>
            <a href='?floor=Laminate33' style='margin:0 4px;padding:5px 11px;border-radius:8px;background:#f1f5f9;color:#334155;text-decoration:none;font-weight:700;'>\u041b\u0430\u043c\u0438\u043d\u0430\u0442 33 \u043a\u043b.</a>
          </div>
          <div style='margin-bottom:8px;font-size:13px;'><b>\u0412\u0430\u043d\u043d\u0430\u044f + \u0434\u0443\u0448\u0435\u0432\u0430\u044f:</b>
            <a href='?tile=Tile60x60' style='margin:0 4px;padding:5px 11px;border-radius:8px;background:#e0f2fe;color:#0369a1;text-decoration:none;font-weight:700;'>\u041a\u0435\u0440\u0430\u043c\u043e\u0433\u0440\u0430\u043d\u0438\u0442 60&times;60</a>
            <a href='?tile=Tile120x60' style='margin:0 4px;padding:5px 11px;border-radius:8px;background:#e0f2fe;color:#0369a1;text-decoration:none;font-weight:700;'>\u041a\u0440\u0443\u043f\u043d\u044b\u0439 120&times;60</a>
            <a href='?tile=Mosaic' style='margin:0 4px;padding:5px 11px;border-radius:8px;background:#f1f5f9;color:#334155;text-decoration:none;font-weight:700;'>\u041f\u043b\u0438\u0442\u043a\u0430 + \u043c\u043e\u0437\u0430\u0438\u043a\u0430</a>
          </div>
          <div style='font-size:13px;'><b>\u0421\u0442\u0435\u043d\u044b \u0438 \u043e\u043a\u043d\u0430:</b>
            <a href='?wall=Flizelin' style='margin:0 4px;padding:5px 11px;border-radius:8px;background:#ecfdf5;color:#047857;text-decoration:none;font-weight:700;'>\u0424\u043b\u0438\u0437\u0435\u043b\u0438\u043d\u043e\u0432\u044b\u0435 \u043e\u0431\u043e\u0438</a>
            <a href='?wall=Paintable' style='margin:0 4px;padding:5px 11px;border-radius:8px;background:#ecfdf5;color:#047857;text-decoration:none;font-weight:700;'>\u041e\u0431\u043e\u0438 \u043f\u043e\u0434 \u043f\u043e\u043a\u0440\u0430\u0441\u043a\u0443</a>
            <a href='?sill=Danke_Moeller' style='margin:0 4px;padding:5px 11px;border-radius:8px;background:#fef3c7;color:#b45309;text-decoration:none;font-weight:700;'>\u041f\u043e\u0434\u043e\u043a\u043e\u043d\u043d\u0438\u043a\u0438 Danke/Moeller</a>
          </div>
        </div>
        <div style='background:#fff;border:1px solid #e2e8f0;border-radius:16px;padding:18px;overflow-x:auto;'>
          <h3 style='margin:0 0 10px;font-size:16px;'>2. \u0421\u043c\u0435\u0442\u0430 \u0440\u0430\u0431\u043e\u0442 \u0438 \u043c\u0430\u0442\u0435\u0440\u0438\u0430\u043b\u043e\u0432 (90 \u043c&sup2;):</h3>
          <table style='width:100%;border-collapse:collapse;'>
            <thead><tr style='background:#f1f5f9;text-align:left;font-size:12px;color:#475569;'><th style='padding:10px;'>\u0423\u0437\u0435\u043b</th><th style='padding:10px;'>\u0420\u0430\u0431\u043e\u0442\u044b \u0438 \u043c\u0430\u0442\u0435\u0440\u0438\u0430\u043b\u044b</th><th style='padding:10px;text-align:right;'>\u041e\u0431\u044a\u0451\u043c</th><th style='padding:10px;text-align:right;'>\u0421\u0443\u043c\u043c\u0430</th></tr></thead>
            <tbody>{rows_html}</tbody>
          </table>
          <div style='margin-top:16px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;'>
            <span style='font-size:13px;color:#64748b;'>&#128247; \u0424\u043e\u0442\u043e \u0438 \u043d\u0430\u043a\u043b\u0430\u0434\u043d\u044b\u0435 \u043f\u043e\u044f\u0432\u044f\u0442\u0441\u044f \u0437\u0434\u0435\u0441\u044c.</span>
            <a href='?approve=1' style='padding:12px 22px;border-radius:12px;background:#10b981;color:#fff;font-weight:800;text-decoration:none;font-size:14px;'>&#9989; \u0421\u043e\u0433\u043b\u0430\u0441\u043e\u0432\u0430\u0442\u044c \u0441\u043c\u0435\u0442\u0443 \u0438 \u043d\u0430\u0447\u0430\u0442\u044c \u0440\u0430\u0431\u043e\u0442\u044b</a>
          </div>
        </div>
      </div>
    <script>function filterRoom(kw){document.querySelectorAll('tbody tr').forEach(r=>{r.style.display=(!kw||r.textContent.indexOf(kw)!==-1)?'':'none';});}</script></body></html>"""
    return HttpResponse(html)
