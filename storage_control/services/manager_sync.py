from storage_control.models import PortalComposerProfile, KeyChangeAuditLog
from storage_control.client_cabinet import _get_client_state, PRICE_DELTA, LABELS
from storage_control.services.finishing_estimator_yozhik import build_house_finishing_kp

def get_synced_manager_data(prof_id=None, area=90.0, walls=270.0) -> dict:
    profiles = list(PortalComposerProfile.objects.order_by("-id")[:10])
    prof = PortalComposerProfile.objects.filter(id=prof_id).first() if prof_id else (profiles[0] if profiles else None)
    pid = getattr(prof, "id", 1)
    cname = prof.customer_name if prof and "FamilyMiro" not in (prof.customer_name or "") else "\u0420\u044b\u0431\u043a\u0438\u043d \u2014 \u0427\u0430\u0441\u0442\u043d\u044b\u0439 \u0434\u043e\u043c"

    k = round(area / 90.0, 2)
    st = _get_client_state(pid)
    kp_live = build_house_finishing_kp(area_m2=area, client_name=cname, save_to_db=False)
    revenue = round(kp_live["total_rub"] + sum(PRICE_DELTA.get(v, 0) for v in st.values()))
    work_only = round(revenue * 0.68)
    materials = revenue - work_only

    crew = [
        {"role": "\u042d\u043b\u0435\u043a\u0442\u0440\u043e\u043c\u043e\u043d\u0442\u0430\u0436\u043d\u0438\u043a (1 \u043c\u0430\u0441\u0442\u0435\u0440)", "days": max(1, round(7 * k)), "day_rate": 9800, "total": round(7 * k * 9800), "scope": "\u0428\u0442\u0440\u043e\u0431\u044b, 45 \u043f\u043e\u0434\u0440\u043e\u0437\u0435\u0442\u043d\u0438\u043a\u043e\u0432, \u0449\u0438\u0442, \u0431\u0440\u0430, \u0434\u043e\u043c\u043e\u0444\u043e\u043d"},
        {"role": "\u041c\u0430\u043b\u044f\u0440-\u0448\u0442\u0443\u043a\u0430\u0442\u0443\u0440 (2 \u043c\u0430\u0441\u0442\u0435\u0440\u0430)", "days": max(1, round(14 * k)), "day_rate": 8200, "total": round(14 * k * 8200 * 2), "scope": f"\u0428\u0442\u0443\u043a\u0430\u0442\u0443\u0440\u043a\u0430 + \u0448\u043f\u0430\u043a\u043b\u0451\u0432\u043a\u0430 + \u043e\u0431\u043e\u0438 ({walls} \u043c2)"},
        {"role": "\u041f\u043b\u0438\u0442\u043e\u0447\u043d\u0438\u043a-\u0443\u043d\u0438\u0432\u0435\u0440\u0441\u0430\u043b (1 \u043c\u0430\u0441\u0442\u0435\u0440)", "days": max(1, round(10 * k)), "day_rate": 9500, "total": round(10 * k * 9500), "scope": "\u0412\u0430\u043d\u043d\u0430\u044f, \u0434\u0443\u0448, \u043e\u0442\u043a\u043e\u0441\u044b, 11 \u043f\u043e\u0434\u043e\u043a\u043e\u043d\u043d\u0438\u043a\u043e\u0432"},
        {"role": "\u041c\u043e\u043d\u0442\u0430\u0436\u043d\u0438\u043a \u043f\u043e\u043b\u043e\u0432, \u0434\u0432\u0435\u0440\u0435\u0439 \u0438 \u043f\u043e\u0442\u043e\u043b\u043a\u043e\u0432 (2 \u043c\u0430\u0441\u0442.)", "days": max(1, round(5 * k)), "day_rate": 8800, "total": round(5 * k * 8800 * 2), "scope": f"\u041f\u043e\u043b + \u043f\u043e\u0442\u043e\u043b\u043a\u0438 ({area} \u043c2) + \u0434\u0432\u0435\u0440\u0438"},
    ]
    fot = sum(x["total"] for x in crew)
    overhead = round(work_only * 0.12)
    margin = work_only - fot - overhead
    pushes = list(KeyChangeAuditLog.objects.filter(canonical_key=f"CLIENT-{pid}").order_by("-id").values_list("action", "new_alias")[:5])
    choices = {k: LABELS.get(v, v) for k, v in st.items()}
    return {"pid": pid, "cname": cname, "area": area, "revenue": revenue, "work_only": work_only, "materials": materials, "fot": fot, "overhead": overhead, "margin": margin, "crew": crew, "pushes": pushes, "choices": choices}
