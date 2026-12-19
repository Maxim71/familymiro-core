from datetime import date
from storage_control.services.sokol_quality_sanitizer import audit_sokol_parser_quality


    from storage_control.models import KeyChangeAuditLog as _KLog
    _done_rows = list(_KLog.objects.filter(action__in=["PRORAB_STAGE_DONE", "PRORAB_PHOTO_SOKOL", "ETAZON_CONFIRMED"]).order_by("-id")[:12])
    _ojr_html = "".join(f"<div style='padding:8px 12px;border-bottom:1px solid #1e293b;display:flex;justify-content:space-between;font-size:13px;'><span>&#9989; <b>{x.new_alias}</b> <small style='color:#94a3b8;'>({x.action})</small></span><span style='color:#34d399;font-weight:700;'>\u0421\u0438\u043d\u0445\u0440\u043e\u043d\u0438\u0437\u0438\u0440\u043e\u0432\u0430\u043d\u043e \u0401\u0436\u0438\u043a\u043e\u043c</span></div>" for x in _done_rows) or "<div style='padding:10px;color:#94a3b8;font-size:13px;'>\u041e\u0436\u0438\u0434\u0430\u0435\u0442 \u043e\u0442\u043c\u0435\u0442\u043a\u0438 \u0438\u0437 \u041a\u0430\u0431\u0438\u043d\u0435\u0442\u0430 \u041f\u0440\u043e\u0440\u0430\u0431\u0430...</div>"

def generate_all_construction_journals(doc, moto_hours: float = 8.0, concrete_m3: float = 24.5) -> dict:
    today = date.today().strftime("%d.%m.%Y")
    q_audit = audit_sokol_parser_quality(doc)
    items = q_audit["clean_items"]
    rd = getattr(doc, "title", "02-24.0454-AR0.pdf")
    ozr = [{"date": today, "work": it.material_name[:85], "qty": f"{it.required_qty} {it.unit}", "rd": rd} for it in items[:12]]
    concrete = [{"date": today, "zone": "\u041c\u043e\u043d\u043e\u043b\u0438\u0442 (\u0422\u0438\u043f 1)", "class": "B25 W6 F150", "volume_m3": concrete_m3}]
    machinery = [{"date": today, "moto_hours": moto_hours, "fuel_l": round(moto_hours * 6.5, 1)}]
    electrical = [{"date": today, "insulation_mohm": 450}]
    return {
        "rd_title": rd,
        "quality": q_audit,
        "routine_saved_hours": round(len(ozr) * 0.35 + 2.5, 1),
        "ozr_journal": ozr,
        "concrete_journal": concrete,
        "machinery_journal": machinery,
        "electrical_journal": electrical,
    }
