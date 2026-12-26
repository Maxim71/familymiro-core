import asyncio
from django.http import HttpResponse, JsonResponse
from storage_control.models import PurchaseRequest, KeyChangeAuditLog
from storage_control.services.active_client_sync import get_active_client
from storage_control.services.finishing_estimator_yozhik import build_house_finishing_kp
from storage_control.services.dag_montecarlo_engine import run_yozhik_dag_montecarlo

async def _compute_full_train_path():
    ctx = await asyncio.to_thread(get_active_client)
    kp_task = asyncio.to_thread(build_house_finishing_kp, area_m2=ctx["area_m2"], client_name=ctx["name"], save_to_db=False)
    dag_task = asyncio.to_thread(run_yozhik_dag_montecarlo, brigade="BRIGADE-01", area_m2=ctx["area_m2"], n_sims=1000)
    db_task = asyncio.to_thread(lambda: (PurchaseRequest.objects.count(), KeyChangeAuditLog.objects.filter(action="PRORAB_STAGE_DONE").count()))
    kp, dag, (req_cnt, done_cnt) = await asyncio.gather(kp_task, dag_task, db_task)
    crit_path = " -> ".join(f"{n['code']} ({n['p50_days']}д)" for n in dag["nodes"])
    return {"client": ctx, "total_rub": round(kp["total_rub"]), "prob_pct": dag["prob_on_time_pct"], "p50_days": dag["p50_total_days"], "p90_days": dag["p90_total_days"], "critical_path": crit_path, "parsed_items": req_cnt, "closed_stages": done_cnt, "nodes": dag["nodes"]}

def bronepoezd_full_path_view(request):
    res = asyncio.run(_compute_full_train_path())
    if request.GET.get("format") == "json":
        return JsonResponse(res, json_dumps_params={"ensure_ascii": False, "indent": 2})
    rows = "".join(f"<tr style='border-bottom:1px solid #1e293b;'><td style='padding:9px;color:#38bdf8;font-weight:700;'>{n['code']}</td><td style='padding:9px;'>{n['title']} <small style='color:#94a3b8;'>({n['gesn_code']})</small></td><td style='padding:9px;text-align:right;'>{n['qty']} {n['unit']}</td><td style='padding:9px;text-align:right;color:#34d399;font-weight:700;'>{n['p50_days']} / {n['p90_days']} дн.</td></tr>" for n in res["nodes"])
    return HttpResponse(
        f"<!doctype html><html><head><meta charset='utf-8'><title>Путь Бронепоезда · Полный расчёт</title></head>"
        f"<body style='background:#050914;color:#e2e8f0;font-family:system-ui;padding:22px;max-width:1080px;margin:auto;'>"
        f"<div style='display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #1e293b;padding-bottom:12px;margin-bottom:16px;flex-wrap:wrap;gap:10px;'>"
        f"<div><span style='background:#0ea5e922;color:#38bdf8;padding:4px 10px;border-radius:999px;font-size:11px;font-weight:800;'>ASYNC FULL-PATH ENGINE</span><h2 style='margin:6px 0 0;'>Сквозной путь объекта: {res['client']['name']} ({res['client']['area_m2']:.0f} м&sup2;)</h2></div>"
        f"<div style='display:flex;gap:8px;flex-wrap:wrap;'><a href='/' style='padding:7px 12px;border-radius:8px;background:#0f172a;border:1px solid #38bdf8;color:#38bdf8;text-decoration:none;font-size:12px;'>9 Вагонов</a><a href='/journals/' style='padding:7px 12px;border-radius:8px;background:#0f172a;border:1px solid #10b981;color:#34d399;text-decoration:none;font-size:12px;'>Журналы ОЖР</a><a href='/prorab/' style='padding:7px 12px;border-radius:8px;background:#0f172a;border:1px solid #fbbf24;color:#fbbf24;text-decoration:none;font-size:12px;'>Прораб</a><a href='/client/' style='padding:7px 12px;border-radius:8px;background:#0284c7;color:#fff;text-decoration:none;font-size:12px;'>Заказчик</a></div></div>"
        f"<div style='background:#0b1222;border:1px solid #38bdf8;border-radius:12px;padding:14px;margin-bottom:16px;font-size:13px;'><b>Критический путь (DAG):</b> <span style='color:#34d399;'>{res['critical_path']}</span><br><div style='margin-top:8px;'>Бюджет: <b>{res['total_rub']:,} &#8381;</b> &middot; Вероятность в срок: <b style='color:#34d399;'>{res['prob_pct']}%</b> (P50: {res['p50_days']} дн. / P90: {res['p90_days']} дн.) &middot; Позиций из парсера: <b>{res['parsed_items']}</b> &middot; Закрыто этапов: <b>{res['closed_stages']}</b></div></div>"
        f"<table style='width:100%;border-collapse:collapse;background:#0b1222;border-radius:12px;'><thead><tr style='background:#0f172a;text-align:left;font-size:12px;color:#94a3b8;'><th style='padding:9px;'>Узел</th><th style='padding:9px;'>Этап и норма ГЭСН</th><th style='padding:9px;text-align:right;'>Объём</th><th style='padding:9px;text-align:right;'>Срок P50 / P90</th></tr></thead><tbody>{rows}</tbody></table></body></html>"
    )
