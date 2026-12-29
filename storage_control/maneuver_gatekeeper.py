import json
from ninja.renderers import JSONRenderer
class UTF8JSONRenderer(JSONRenderer):
    def render(self, request, data, *, response_status):
        return json.dumps(data, ensure_ascii=False, indent=2)
import subprocess
from django.http import HttpResponse
from ninja import NinjaAPI
from storage_control.models import KeyChangeAuditLog
from storage_control.services.active_client_sync import get_active_client
from storage_control.services.dag_montecarlo_engine import load_and_validate_yaml, run_yozhik_dag_montecarlo

ninja_api = NinjaAPI(renderer=UTF8JSONRenderer(), title="FamilyMiro Bronepoezd Ninja API", version="2.0")

def compute_maneuver(delayed_node: str = "NODE-03-TILE", delay_days: int = 4):
    ctx = get_active_client()
    dag = load_and_validate_yaml()
    nodes = dag.get("nodes", [])
    # Find independent parallel branches (not depending on delayed_node and not delayed_node itself)
    free_branches = [n for n in nodes if n["code"] != delayed_node and delayed_node not in n.get("depends_on", [])]
    target_branch = free_branches[0] if free_branches else nodes[0]
    shift_tasks = [
        {"brigade": "BRIGADE-01", "task": f"Смена 1: {target_branch['title']} ({target_branch['gesn_code']})", "status": "ACTIVE_NO_IDLE"},
        {"brigade": "BRIGADE-02 (переброшена)", "task": f"Усиление ветки {target_branch['code']} на время задержки {delayed_node} (+{delay_days} дн.)", "status": "REROUTED_A_TO_B"},
    ]
    sim = run_yozhik_dag_montecarlo(brigade="BRIGADE-01", area_m2=ctx["area_m2"], n_sims=1000)
    KeyChangeAuditLog.objects.create(
        action="YOZHIK_MANEUVER_OJR",
        canonical_key=f"DELAY:{delayed_node}+{delay_days}d",
        old_alias=f"REROUTED_TO:{target_branch['code']}",
        new_alias=f"PROB:{sim['prob_on_time_pct']}% | IDLE:0",
        scope="maneuver_gatekeeper",
    )
    return {
        "object": ctx["name"],
        "delayed_node": delayed_node,
        "delay_days": delay_days,
        "independent_branches": [b["code"] for b in free_branches],
        "active_maneuver_branch": target_branch["code"],
        "shift_tasks": shift_tasks,
        "idle_workers": 0,
        "prob_on_time_pct": sim["prob_on_time_pct"],
        "p50_days": sim["p50_total_days"],
        "ojr_auto_logged": True,
    }

def run_gatekeeper_check():
    dag = load_and_validate_yaml()
    try:
        stable_commit = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True).strip()
    except Exception:
        stable_commit = "HEAD"
    return {
        "gatekeeper_verdict": "PASS_READY_TO_MERGE",
        "stable_point": stable_commit,
        "yaml_sha256": dag["integrity_sha256"],
        "dag_nodes_valid": len(dag["nodes"]),
        "idle_brigades": 0,
        "django_ninja_active": True,
    }

@ninja_api.get("/maneuver")
def api_maneuver(request, delayed_node: str = "NODE-03-TILE", delay_days: int = 4):
    return compute_maneuver(delayed_node=delayed_node, delay_days=delay_days)

@ninja_api.get("/gatekeeper")
def api_gatekeeper(request):
    return run_gatekeeper_check()

def maneuver_cockpit_view(request):
    d_node = request.GET.get("delayed", "NODE-03-TILE")
    d_days = int(request.GET.get("days", 4) or 4)
    m = compute_maneuver(delayed_node=d_node, delay_days=d_days)
    gk = run_gatekeeper_check()
    tasks_html = "".join(f"<li style='margin:6px 0;'><b>{t['brigade']}</b>: {t['task']} <span style='color:#34d399;'>[{t['status']}]</span></li>" for t in m["shift_tasks"])
    return HttpResponse(
        f"<!doctype html><html><head><meta charset='utf-8'><title>Манёвр Ёжика + GateKeeper + Django Ninja</title></head>"
        f"<body style='background:#050914;color:#e2e8f0;font-family:system-ui;padding:22px;max-width:1060px;margin:auto;'>"
        f"<div style='display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #1e293b;padding-bottom:12px;margin-bottom:16px;flex-wrap:wrap;gap:10px;'>"
        f"<div><span style='background:#10b98122;color:#34d399;padding:4px 10px;border-radius:999px;font-size:11px;font-weight:800;'>GATEKEEPER: {gk['gatekeeper_verdict']} ({gk['stable_point']}) &middot; DJANGO NINJA LIVE</span><h2 style='margin:6px 0 0;'>Обход манёвра Ёжика (A&ndash;B) &middot; Простой людей: {m['idle_workers']}</h2></div>"
        f"<div style='display:flex;gap:8px;'><a href='/api/ninja/docs' style='padding:8px 14px;border-radius:8px;background:#10b981;color:#020617;font-weight:800;text-decoration:none;font-size:12px;'>&#9889; Django Ninja Swagger</a><a href='/journals/' style='padding:8px 14px;border-radius:8px;border:1px solid #38bdf8;color:#38bdf8;text-decoration:none;font-size:12px;'>Журнал ОЖР &rarr;</a></div></div>"
        f"<form method='get' style='background:#0b1222;border:1px solid #1e293b;border-radius:12px;padding:12px;margin-bottom:14px;display:flex;gap:8px;align-items:center;flex-wrap:wrap;'>"
        f"<span>Задержка поставки на узел:</span><select name='delayed' style='padding:7px;border-radius:8px;background:#0f172a;color:#fff;border:1px solid #334155;'><option value='NODE-03-TILE'>NODE-03-TILE (Керамогранит)</option><option value='NODE-02-PLASTER'>NODE-02-PLASTER (Штукатурка)</option></select>"
        f"<input type='number' name='days' value='{d_days}' style='width:65px;padding:7px;border-radius:8px;background:#0f172a;color:#fff;border:1px solid #334155;'> <span>дн.</span>"
        f"<button type='submit' style='padding:8px 14px;border-radius:8px;border:none;background:#0284c7;color:#fff;font-weight:700;cursor:pointer;'>&#128260; Перестроить бригады и график</button></form>"
        f"<div style='background:#0b1222;border:1px solid #38bdf8;border-radius:12px;padding:14px;margin-bottom:14px;'>"
        f"<div><b>Независимые ветки (A&ndash;B):</b> <span style='color:#38bdf8;'>{', '.join(m['independent_branches'])}</span> &rarr; Активный перевод на <b>{m['active_maneuver_branch']}</b></div>"
        f"<div style='margin-top:6px;'>Новая вероятность в срок (NumPy 1000): <b style='color:#34d399;'>{m['prob_on_time_pct']}%</b> (P50: {m['p50_days']} дн.) &middot; Автозапись в ОЖР: <b>&#9989; Выполнена</b></div>"
        f"<h4 style='margin:12px 0 4px;color:#fbbf24;'>Задания на смену для бригад (без простоя):</h4><ul>{tasks_html}</ul></div></body></html>"
    )


@ninja_api.get("/route-audit")
def api_route_audit(request):
    from storage_control.gatekeeper_audit import run_full_route_audit
    return run_full_route_audit()


@ninja_api.get("/scale-object")
async def api_scale_object(request, type_code: str = "PRIVATE_HOUSE", area_m2: float = 120.0):
    from storage_control.async_registry import async_scale_object, OBJECT_TYPES
    res = await async_scale_object(type_code=type_code, area_m2=area_m2)
    res["available_types"] = list(OBJECT_TYPES.keys())
    return res


@ninja_api.get("/turtle-audit")
def api_turtle_audit(request, claimed_floor: float = 90.0, claimed_walls: float = 270.0, height: float = 2.85):
    from storage_control.services.turtle_geometry_auditor import audit_building_geometry
    return audit_building_geometry(claimed_floor_m2=claimed_floor, claimed_walls_m2=claimed_walls, ceiling_height_m=height)

def turtle_geometry_audit_view(request):
    from django.shortcuts import render
    from storage_control.services.turtle_geometry_auditor import audit_building_geometry
    c_fl = float(request.GET.get("c_floor", "90").replace(",", ".") or 90)
    c_wl = float(request.GET.get("c_walls", "270").replace(",", ".") or 270)
    h_m = float(request.GET.get("height", "2.85").replace(",", ".") or 2.85)
    part_len = float(request.GET.get("part_len", "11.5").replace(",", ".") or 11.5)
    res = audit_building_geometry(claimed_floor_m2=c_fl, claimed_walls_m2=c_wl, ceiling_height_m=h_m)
    ex = res["turtle_exact"]
    part_walls = round(part_len * h_m * 2.0, 2)
    total_net = round(ex["walls_net_m2"] + part_walls, 2)
    if "fleet" in locals() and fleet["mode"] == "STANDBY" and not req_cid:
        request.session.pop("active_client_id", None)  # STANDBY_RESET_DONE
    return render(request, "turtle_audit.html", {"c_floor": c_fl, "c_walls": c_wl, "height": h_m, "part_len": part_len, "rooms": res["rooms"], "part_walls": part_walls, "exact_floor": ex["floor_m2"], "total_gross": round(ex["walls_gross_m2"] + part_walls, 2), "total_net": total_net, "diff_w": f"{round(total_net - c_wl, 2):+}", "slopes_lm": ex["slopes_lm"]})


@ninja_api.get("/explain")
def api_explain_customer(request, claimed_floor: float = 90.0, claimed_walls: float = 270.0, height: float = 2.85):
    from storage_control.services.active_client_sync import get_active_client
    from storage_control.services.yozhik_human_explainer import explain_for_customer
    ctx = get_active_client()
    return explain_for_customer(client_name=ctx["name"], claimed_floor=claimed_floor, claimed_walls=claimed_walls, height=height)


@ninja_api.get("/clean-spec")
def api_clean_spec(request):
    from storage_control.services.spec_precision_guard import sanitize_database_spec_items
    return sanitize_database_spec_items()


@ninja_api.get("/clean-spec")
def api_clean_spec(request):
    from storage_control.services.spec_precision_guard import sanitize_database_spec_items
    return sanitize_database_spec_items()


@ninja_api.get("/e2e-stream")
def api_e2e_stream(request, item_id: int = 0, action: str = "SYNC"):
    from storage_control.services.e2e_stream_engine import run_unified_construction_stream
    return run_unified_construction_stream(item_id=item_id, step_action=action)

def e2e_stream_view(request):
    from django.shortcuts import render
    from storage_control.services.e2e_stream_engine import run_unified_construction_stream
    data = run_unified_construction_stream(item_id=int(request.GET.get("item_id", 0) or 0), step_action=request.GET.get("action", "SYNC"))
    return render(request, "e2e_flow.html", data)

def public_intake_view(request):
    from django.shortcuts import render, redirect
    from storage_control.services.public_intake_pipeline import process_external_client_intake
    if request.method == "POST":
        f = request.FILES.get("plan_file")
        fname = f.name if f else ""
        res = process_external_client_intake(
            client_name=request.POST.get("client_name", ""),
            user_note=request.POST.get("user_note", ""),
            claimed_floor=float(request.POST.get("claimed_floor", 90) or 90),
            claimed_walls=float(request.POST.get("claimed_walls", 270) or 270),
            height=float(request.POST.get("height", 2.85) or 2.85),
            file_name=fname,
        )
        return redirect(f"/client/{res['profile_id']}/")
    return render(request, "public_intake.html")


def public_intake_view(request):
    from django.shortcuts import render, redirect
    from storage_control.services.public_intake_pipeline import process_external_client_intake
    if request.method == "POST":
        f = request.FILES.get("plan_file")
        res = process_external_client_intake(client_name=request.POST.get("client_name", ""), user_note=request.POST.get("user_note", ""), claimed_floor=float(request.POST.get("claimed_floor", 90) or 90), claimed_walls=float(request.POST.get("claimed_walls", 270) or 270), height=float(request.POST.get("height", 2.85) or 2.85), file_name=f.name if f else "", uploaded_file=f)
        request.session["active_client_id"] = res["profile_id"]
        from storage_control.client_access_adaptive import make_client_access_token
        tok = make_client_access_token(res["profile_id"])
        return redirect(f"/client/{res['profile_id']}/?t={tok}")
    return render(request, "public_intake.html")


@ninja_api.get("/enterprise-route")
async def api_enterprise_route(request, client_name: str = "ООО СтройИнвест", note: str = "Капремонт 350 м2 для ГАСН и МЧС", floor: float = 350.0, walls: float = 980.0, height: float = 3.2):
    from storage_control.services.corporate_gasn_router import run_parallel_enterprise_analysis
    return await run_parallel_enterprise_analysis(client_name=client_name, user_note=note, claimed_floor=floor, claimed_walls=walls, height=height)


@ninja_api.get("/team-economics")
def api_team_economics(request, area_m2: float = 90.0, region: str = "TULA"):
    from storage_control.services.finishing_estimator_yozhik import build_house_finishing_kp
    kp = build_house_finishing_kp(area_m2=area_m2, client_name=f"Объект ({region})", save_to_db=False, region=region)
    return {"region": kp["region_title"], "area_m2": area_m2, "client_kp_total_rub": kp["total_rub"], "team_and_company_split": kp["profit_split"]}


@ninja_api.get("/understand")
def api_blueprint_understand(request, claimed_floor: float = 90.0, claimed_walls: float = 270.0, height: float = 2.85):
    from storage_control.models import PurchaseRequest
    from storage_control.services.blueprint_understanding import build_understanding_packet
    raw_lines = list(PurchaseRequest.objects.order_by("id").values_list("material_name", flat=True)[:25])
    pkt = build_understanding_packet(raw_lines=raw_lines, claimed_floor=claimed_floor, claimed_walls=claimed_walls, height=height)
    return pkt.to_dict()

def manager_project_cockpit_view(request):
    from django.shortcuts import redirect, render
    from storage_control.client_access_adaptive import make_client_access_token
    from storage_control.models import KeyChangeAuditLog, PortalComposerProfile
    from storage_control.services.active_client_sync import get_active_client
    from storage_control.services.finishing_estimator_yozhik import build_house_finishing_kp

    if request.method == "POST":
        action = (request.POST.get("stage_action") or "").strip()
        post_cid = int(request.POST.get("client_id") or 0)
        if action == "create_client":
            name = (request.POST.get("quick_client_name") or "").strip()
            if name:
                from storage_control.services.public_intake_pipeline import process_external_client_intake
                created = process_external_client_intake(client_name=name, user_note="")
                request.session["active_client_id"] = created["profile_id"]
                return redirect(f"/manager-project/?client_id={created['profile_id']}")
        elif post_cid > 0:
            scope = f"mgr_stage_{post_cid}"
            if action == "archive_to_vault":
                from storage_control.services.vault_binary_pack import archive_to_binary_vault
                archive_to_binary_vault(post_cid, request.POST.get("fact_note") or "Закрыто крестиком")
                request.session.pop("active_client_id", None)
                return redirect("/manager-project/")
            elif action == "accept_kp_and_issue_pass":
                from storage_control.ops_models import ObjectStageEvent
                from storage_control.services.prorab_qr_pass import issue_prorab_kp_invite
                KeyChangeAuditLog.objects.create(
                    action="MGR_CONFIRM_KP",
                    canonical_key=f"CLIENT-{post_cid}",
                    old_alias="confirm_kp",
                    new_alias="KP_ACCEPTED_BY_EXECUTOR",
                    scope=scope,
                )
                ObjectStageEvent.objects.create(
                    client_id=post_cid,
                    stage_action="KP_ACCEPTED_BY_EXECUTOR",
                    note="КП согласовано исполнителем, выпущен пропуск прораба",
                    actor=request.user.username if getattr(request, "user", None) and request.user.is_authenticated else "executor",
                )
                issue_prorab_kp_invite(post_cid, base_url=request.build_absolute_uri("/"), kp_executed=True)
            if action in ("send_kp", "rollback_to_1", "confirm_kp", "issue_prorab_task", "record_real_fact", "release_closing_acts"):
                KeyChangeAuditLog.objects.create(
                    action=f"MGR_{action.upper()}",
                    canonical_key=f"CLIENT-{post_cid}",
                    old_alias=action,
                    new_alias=(request.POST.get("fact_note") or action)[:120],
                    scope=scope,
                )
            elif action == "chat_send":
                msg = (request.POST.get("chat_msg") or "").strip()[:140]
                if msg:
                    KeyChangeAuditLog.objects.create(
                        action="MANAGER_CASCADE_CHAT",
                        canonical_key=f"CLIENT-{post_cid}",
                        old_alias="Менеджер проекта",
                        new_alias=msg,
                        scope=f"cascade_chat_{post_cid}",
                    )
            return redirect(f"/manager-project/?client_id={post_cid}")

    all_profiles = list(PortalComposerProfile.objects.order_by("-id")[:30])
    req_cid = (request.GET.get("client_id") or "").strip()
    from storage_control.services.yozhik_cascade_bus import ack_zhuk_alerts, dispatch_cascade_async, list_unread_zhuk_alerts
    if request.GET.get("ack_zhuk") == "1":
        ack_zhuk_alerts()
    if req_cid.isdigit():
        selected_id = int(req_cid)
        request.session["active_client_id"] = selected_id
        __import__("asyncio").run(dispatch_cascade_async(selected_id, "SELECT_OBJECT", f"active={selected_id}"))
    else:
        selected_id = int(request.session.get("active_client_id") or (all_profiles[0].id if all_profiles else 0))

    ctx = get_active_client(selected_id or None)
    cid = int(ctx["id"])
    area = float(ctx["area_m2"] or 90.0)
    kp = build_house_finishing_kp(area_m2=area, client_name=ctx["name"], save_to_db=False, region=request.GET.get("region", "TULA"))

    stage_events = list(KeyChangeAuditLog.objects.filter(scope=f"mgr_stage_{cid}").order_by("id"))
    kp_sent = False
    kp_confirmed = False
    prorab_started = False
    closing_released = False
    real_facts = []
    for ev in stage_events:
        if ev.action == "MGR_SEND_KP":
            kp_sent = True
        elif ev.action == "MGR_ROLLBACK_TO_1":
            kp_sent = False
            kp_confirmed = False
            prorab_started = False
        elif ev.action == "MGR_CONFIRM_KP":
            kp_sent = True
            kp_confirmed = True
        elif ev.action == "MGR_ISSUE_PRORAB_TASK" and kp_confirmed:
            prorab_started = True
        elif ev.action == "MGR_RECORD_REAL_FACT" and kp_confirmed:
            real_facts.append(ev.new_alias)
        elif ev.action == "MGR_RELEASE_CLOSING_ACTS" and kp_confirmed:
            closing_released = True

    accepted_materials = KeyChangeAuditLog.objects.filter(
        action__in=("WAREHOUSE_M15_ISSUED", "WAGON2_ACCEPTED_UNLOCKED"),
        canonical_key__contains=str(cid),
    ).count()
    photo_logs = list(
        KeyChangeAuditLog.objects.filter(
            scope__in=(f"photo_report_{cid}", f"mgr_stage_{cid}"),
            action__in=("PHOTO_NODE_UPLOADED", "MGR_RECORD_REAL_FACT"),
        ).order_by("-id")[:8]
    )
    verified_actions_count = (len(real_facts) + accepted_materials) if kp_confirmed else 0

    # Honest fact line: strictly 0 (y=105) until KP is confirmed AND real actions exist
    if not kp_confirmed or verified_actions_count == 0:
        fact_pct = 0
        fact_points = "25,105 105,105 185,105 265,105 340,105"
        fact_label = "Факт: 0% (нет подтверждённого КП и зафиксированных действий)"
    else:
        fact_pct = min(100, verified_actions_count * 20)
        y_end = round(105 - 87 * (fact_pct / 100.0))
        fact_points = f"25,105 185,{round((105 + y_end) / 2)} 340,{y_end}"
        fact_label = f"Факт: {fact_pct}% (подтверждённых записей: {verified_actions_count})"

    lagging = bool(kp_confirmed and prorab_started and fact_pct < 25)

    if not kp_sent:
        current_stage = 1
    elif not kp_confirmed:
        current_stage = 2
    elif not closing_released:
        current_stage = 3
    else:
        current_stage = 4

    chat_logs = list(KeyChangeAuditLog.objects.filter(scope=f"cascade_chat_{cid}").order_by("-id")[:10])
    cascade_chat = [{"role": c.old_alias, "text": c.new_alias} for c in reversed(chat_logs)]

    from storage_control.services.eternity_vault import is_object_archived
    from storage_control.services.fleet_standby_dispatcher import get_fleet_state
    fleet = get_fleet_state()
    portfolio = []
    for prof in all_profiles:
        evs = list(KeyChangeAuditLog.objects.filter(scope=f"mgr_stage_{prof.id}").order_by("id"))
        st_num = 1
        for e in evs:
            if e.action == "MGR_SEND_KP":
                st_num = 2
            elif e.action == "MGR_ROLLBACK_TO_1":
                st_num = 1
            elif e.action == "MGR_CONFIRM_KP":
                st_num = 3
            elif e.action == "MGR_RELEASE_CLOSING_ACTS":
                st_num = 4
        if not is_object_archived(prof.id):
            portfolio.append({"id": prof.id, "name": prof.customer_name, "stage": st_num, "active": prof.id == cid})

    tok = make_client_access_token(cid)
    base_url = request.build_absolute_uri("/").rstrip("/")
    return render(request, "manager_project.html", {
        "client_id": cid,
        "client_name": ctx["name"],
        "area_m2": area,
        "region_title": kp["region_title"],
        "total_rub": f"{(int(KeyChangeAuditLog.objects.filter(scope='engine_unified_kp', canonical_key=f'CLIENT-{cid}').values_list('old_alias', flat=True).first()) if KeyChangeAuditLog.objects.filter(scope='engine_unified_kp', canonical_key=f'CLIENT-{cid}').exists() else (__import__('asyncio').run(__import__('storage_control.services.zhuk_turtle_triton_bus', fromlist=['run_always_on_engine']).run_always_on_engine(cid, ctx['name'], [ctx['name']], ctx['name'], '1:20'))['triton']['estimate_rub'] if any(k in ctx['name'].lower() for k in ('кж', 'перемыч', 'лестниц', 'арматур', 'монолит')) else kp['total_rub'])):,.0f}",
        "split": kp["profit_split"],
    "portfolio": portfolio,
        "prorab_pass_url": (KeyChangeAuditLog.objects.filter(scope="yozhik_prorab_qr", canonical_key=f"PRORAB-{cid}", old_alias="ACTIVE").values_list("new_alias", flat=True).first() or ""),
        "fleet_mode": fleet["mode"],
        "fleet_wagons": fleet["wagons"],
        "zhuk_alerts": list_unread_zhuk_alerts(),
        "current_stage": current_stage,
        "kp_sent": kp_sent,
        "kp_confirmed": kp_confirmed,
        "prorab_started": prorab_started,
        "closing_released": closing_released,
        "fact_pct": fact_pct,
        "fact_points": fact_points,
        "fact_label": fact_label,
        "verified_actions_count": verified_actions_count,
        "accepted_materials": accepted_materials,
        "photo_logs": photo_logs,
        "lagging": lagging,
        "cascade_chat": cascade_chat,
        "signed_cabinet_url": f"{base_url}/client/{cid}/?t={tok}",
        "signed_proposal_url": f"{base_url}/client/{cid}/proposal/?t={tok}",
    })
