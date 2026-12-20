from django.http import HttpResponse, JsonResponse
from storage_control.services.active_client_sync import get_active_client, register_and_sync_new_client
from storage_control.services.finishing_estimator_yozhik import build_house_finishing_kp
from storage_control.services.dag_montecarlo_engine import run_yozhik_dag_montecarlo, register_qr_pass

def dag_montecarlo_pulse_view(request):
    ctx = get_active_client()
    brigade = request.GET.get("brigade", "BRIGADE-01").strip()
    sim = run_yozhik_dag_montecarlo(brigade=brigade, area_m2=ctx["area_m2"])
    return JsonResponse(sim, json_dumps_params={"ensure_ascii": False, "indent": 2})

def business_hub_view(request):
    notice = ""
    new_obj = request.GET.get("new_object", "").strip()
    if new_obj:
        ctx = register_and_sync_new_client(new_obj)
        notice = f"&#9989; \u041e\u0431\u044a\u0435\u043a\u0442 \u0437\u0430\u043f\u0443\u0449\u0435\u043d: <b>{ctx['name']}</b> ({ctx['area_m2']} \u043c&sup2;)"
    else:
        ctx = get_active_client()
    brigade = request.GET.get("brigade", "BRIGADE-01").strip()
    if request.GET.get("qr_worker"):
        r = register_qr_pass(worker=request.GET.get("qr_worker", "Master"), brigade=brigade, node_code=request.GET.get("node_code", "NODE-02-PLASTER"), mode=request.GET.get("mode", "EXISTING_NODE"), event=request.GET.get("event", "IN"))
        notice = f"&#127915; QR: <b>{r['worker']}</b> &rarr; {r['node_code']} ({r['event']})"
    kp = build_house_finishing_kp(area_m2=ctx["area_m2"], client_name=ctx["name"], save_to_db=False)
    sim = run_yozhik_dag_montecarlo(brigade=brigade, area_m2=ctx["area_m2"], n_sims=1000)
    revenue = round(kp["total_rub"])
    materials, fot, reserve_10 = round(revenue * 0.31), round(revenue * 0.51), round(revenue * 0.10)
    net_margin = revenue - materials - fot
    if request.GET.get("format") == "json":
        return JsonResponse({"object": ctx, "finance": {"revenue": revenue, "materials": materials, "fot": fot, "reserve_10": reserve_10, "net_margin": net_margin}, "dag_montecarlo": sim}, json_dumps_params={"ensure_ascii": False, "indent": 2})

    nodes_rows = ""
    for n in sim["nodes"]:
        sols = "".join(f"<div style='font-size:12px;color:#fbbf24;margin-top:3px;'>&#9888; {s['problem']} &rarr; <span style='color:#34d399;'>{s['solution']} (+{s['extra_hours']}\u0447)</span></div>" for s in n["typical_solutions"])
        nodes_rows += f"<tr style='border-bottom:1px solid #1e293b;'><td style='padding:10px;'><b style='color:#38bdf8;'>{n['code']}</b><br><small style='color:#94a3b8;'>{n['gesn_code']}</small></td><td style='padding:10px;'><b>{n['title']}</b>{sols}</td><td style='padding:10px;text-align:right;'>{n['qty']} {n['unit']}</td><td style='padding:10px;text-align:right;font-weight:700;'>P50: {n['p50_days']}\u0434 / P90: {n['p90_days']}\u0434</td></tr>"
    return HttpResponse(f"""<!doctype html><html><head><meta charset='utf-8'><title>\u0411\u0438\u0437\u043d\u0435\u0441-\u042f\u0434\u0440\u043e &middot; FamilyMiro</title></head>
    <body style='background:#050914;color:#e2e8f0;font-family:system-ui;padding:22px;max-width:1120px;margin:auto;'>
      <div style='display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #1e293b;padding-bottom:14px;margin-bottom:16px;flex-wrap:wrap;gap:10px;'>
        <div><span style='background:#0ea5e922;color:#38bdf8;padding:4px 10px;border-radius:999px;font-size:11px;font-weight:800;'>UNIFIED BUSINESS CORE &middot; SHA256: {sim['yaml_integrity']}</span><h1 style='margin:6px 0 0;font-size:22px;'>{ctx['name']} ({ctx['area_m2']:.0f} \u043c&sup2;)</h1></div>
        <div style='display:flex;gap:8px;flex-wrap:wrap;'>
          <a href='/client/' style='padding:8px 14px;border-radius:10px;background:#0284c7;color:#fff;text-decoration:none;font-size:12px;font-weight:700;'>\u041a\u0430\u0431\u0438\u043d\u0435\u0442 \u0417\u0430\u043a\u0430\u0437\u0447\u0438\u043a\u0430</a>
          <a href='/prorab/' style='padding:8px 14px;border-radius:10px;background:#0f172a;border:1px solid #38bdf8;color:#38bdf8;text-decoration:none;font-size:12px;font-weight:700;'>\u041a\u0430\u0431\u0438\u043d\u0435\u0442 \u041f\u0440\u043e\u0440\u0430\u0431\u0430</a>
          <a href='/journals/' style='padding:8px 14px;border-radius:10px;background:#0f172a;border:1px solid #10b981;color:#34d399;text-decoration:none;font-size:12px;font-weight:700;'>\u0410\u043a\u0442\u044b \u0438 \u041e\u0416\u0420</a>
        </div>
      </div>
      {f"<div style='background:#064e3b;border:1px solid #10b981;color:#34d399;padding:10px 14px;border-radius:10px;margin-bottom:14px;'>{notice}</div>" if notice else ""}
      <div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(190px,1fr));gap:12px;margin-bottom:16px;'>
        <div style='background:#0f172a;border:1px solid #1e293b;border-radius:12px;padding:14px;'><small style='color:#94a3b8;'>\u041a\u043e\u043d\u0442\u0440\u0430\u043a\u0442 (\u041a\u041f):</small><div style='font-size:20px;font-weight:900;color:#fff;'>{revenue:,} &#8381;</div></div>
        <div style='background:#0f172a;border:1px solid #1e293b;border-radius:12px;padding:14px;'><small style='color:#94a3b8;'>\u041c\u0430\u0442\u0435\u0440\u0438\u0430\u043b\u044b + \u0424\u041e\u0422:</small><div style='font-size:20px;font-weight:800;color:#38bdf8;'>{materials + fot:,} &#8381;</div></div>
        <div style='background:#0f172a;border:1px solid #1e293b;border-radius:12px;padding:14px;'><small style='color:#fbbf24;'>\u0421\u0442\u0440\u0430\u0445\u043e\u0432\u043a\u0430 10%:</small><div style='font-size:20px;font-weight:800;color:#fbbf24;'>{reserve_10:,} &#8381;</div></div>
        <div style='background:#064e3b66;border:1px solid #10b981;border-radius:12px;padding:14px;'><small style='color:#6ee7b7;'>\u0427\u0438\u0441\u0442\u0430\u044f \u043c\u0430\u0440\u0436\u0430:</small><div style='font-size:20px;font-weight:900;color:#34d399;'>{net_margin:,} &#8381;</div></div>
        <div style='background:#0f172a;border:1px solid #38bdf8;border-radius:12px;padding:14px;'><small style='color:#38bdf8;'>\u0412\u0435\u0440\u043e\u044f\u0442\u043d\u043e\u0441\u0442\u044c \u0401\u0436\u0438\u043a\u0430 (1000):</small><div style='font-size:20px;font-weight:900;color:#34d399;'>{sim['prob_on_time_pct']}% <small style='font-size:11px;'>({sim['brigade_pace_k']}x)</small></div></div>
      </div>
      <div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:12px;margin-bottom:16px;'>
        <form method='get' style='background:#0b1222;border:1px solid #1e293b;border-radius:12px;padding:12px;display:flex;gap:8px;'>
          <input type='text' name='new_object' placeholder='\u041d\u043e\u0432\u044b\u0439 \u043e\u0431\u044a\u0435\u043a\u0442 (\u041a\u043e\u0442\u0442\u0435\u0434\u0436 145 \u043c2)...' style='flex:1;padding:8px;border-radius:8px;border:1px solid #334155;background:#0f172a;color:#fff;font-size:12px;'>
          <button type='submit' style='padding:8px 14px;border-radius:8px;border:none;background:#0284c7;color:#fff;font-weight:700;font-size:12px;cursor:pointer;'>+ \u041e\u0431\u044a\u0435\u043a\u0442</button>
        </form>
        <form method='get' style='background:#0b1222;border:1px solid #1e293b;border-radius:12px;padding:12px;display:flex;gap:6px;'>
          <input type='text' name='qr_worker' placeholder='QR-\u043f\u0440\u043e\u043f\u0443\u0441\u043a: \u0418\u043c\u044f \u043c\u0430\u0441\u0442\u0435\u0440\u0430' style='flex:1;padding:8px;border-radius:8px;border:1px solid #334155;background:#0f172a;color:#fff;font-size:12px;'>
          <select name='event' style='padding:8px;border-radius:8px;background:#0f172a;color:#fff;border:1px solid #334155;font-size:12px;'><option value='IN'>IN</option><option value='OUT'>OUT</option></select>
          <button type='submit' style='padding:8px 14px;border-radius:8px;border:none;background:#10b981;color:#020617;font-weight:800;font-size:12px;cursor:pointer;'>QR</button>
        </form>
      </div>
      <div style='background:#0b1222;border:1px solid #1e293b;border-radius:14px;padding:14px;'>
        <table style='width:100%;border-collapse:collapse;'><thead><tr style='background:#0f172a;text-align:left;font-size:12px;color:#94a3b8;'><th style='padding:10px;'>\u0423\u0437\u0435\u043b DAG / \u0413\u042d\u0421\u041d</th><th style='padding:10px;'>\u0420\u0430\u0431\u043e\u0442\u044b \u0438 \u0410\u043b\u044c\u0431\u043e\u043c \u0442\u0438\u043f\u043e\u0432\u044b\u0445 \u0440\u0435\u0448\u0435\u043d\u0438\u0439</th><th style='padding:10px;text-align:right;'>\u041e\u0431\u044a\u0451\u043c</th><th style='padding:10px;text-align:right;'>\u041f\u0440\u043e\u0433\u043d\u043e\u0437 NumPy</th></tr></thead><tbody>{nodes_rows}</tbody></table>
      </div>
    </body></html>""")
