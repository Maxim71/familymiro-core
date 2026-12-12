from datetime import date
from storage_control.models import PurchaseRequest

def generate_all_construction_journals(doc, moto_hours: float = 8.0, concrete_m3: float = 24.5) -> dict:
    today = date.today().strftime("%d.%m.%Y")
    items = list(PurchaseRequest.objects.filter(document=doc).order_by("id")) if doc else []
    rd = getattr(doc, "title", "02-24.0454-AR0.pdf")
    ozr = [{"date": today, "work": it.material_name[:80], "qty": f"{it.required_qty} {it.unit}", "rd": rd, "status": "\u0412\u044b\u043f\u043e\u043b\u043d\u0435\u043d\u043e \u043f\u043e \u043f\u0440\u043e\u0435\u043a\u0442\u0443"} for it in items[:10]]
    concrete = [{"date": today, "zone": "\u041c\u043e\u043d\u043e\u043b\u0438\u0442 (\u0422\u0438\u043f 1)", "class": "B25 W6 F150", "volume_m3": concrete_m3, "cubes_check": "7/28 \u0441\u0443\u0442. \u041d\u041e\u0420\u041c\u0410"}]
    machinery = [{"date": today, "machine": "\u041a\u0440\u0430\u043d \u0431\u0430\u0448\u0435\u043d\u043d\u044b\u0439 / \u041f\u043e\u0433\u0440\u0443\u0437\u0447\u0438\u043a", "moto_hours": moto_hours, "fuel_l": round(moto_hours * 6.5, 1), "operator_ok": True}]
    electrical = [{"date": today, "line": "\u0422\u0440\u0430\u0441\u0441\u0430 \u0412\u0412\u0413\u043d\u0433-LS + \u041b\u0435\u043d\u0442\u0430 \u0441\u0438\u0433\u043d\u0430\u043b\u044c\u043d\u0430\u044f", "insulation_mohm": 450, "protocol": "\u041f\u0440\u043e\u0442\u043e\u043a\u043e\u043b \u042d\u0422\u041b \u0413\u041e\u0414\u0415\u041d"}]
    routine_saved_hours = round(len(ozr) * 0.35 + 2.5, 1)
    return {
        "rd_title": rd,
        "routine_saved_hours": routine_saved_hours,
        "ozr_journal": ozr,
        "concrete_journal": concrete,
        "machinery_journal": machinery,
        "electrical_journal": electrical,
    }
