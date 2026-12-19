from datetime import date
from storage_control.services.sokol_quality_sanitizer import audit_sokol_parser_quality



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
