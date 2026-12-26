from storage_control.services.calibration_loader import get_calibration
import asyncio
import re
from storage_control.models import KeyChangeAuditLog

REBAR_KG_PER_M = {
    6: 0.222,
    8: 0.395,
    10: 0.617,
    12: 0.888,
    14: 1.210,
    16: 1.580,
    18: 2.000,
    20: 2.470,
    22: 2.980,
    25: 3.850,
}

def _zhuk_parse_kzh(lines: list[str], note: str) -> dict:
    blob = " ".join(lines + [note or ""])
    low = blob.lower()
    is_kzh = any(k in low for k in ("кж", "арматур", "бетон", "лестниц", "марш", "а500", "a500", "а240", "a240", "в25", "b25", "в30", "b30", "монолит", "опалуб"))

    m_vol = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:м3|м³|куб)", low)
    concrete_m3 = float(m_vol.group(1).replace(",", ".")) if m_vol else 0.0

    rebar_hits = []
    for m in re.finditer(r"(?:Ø|ø|d|ф|диаметр\s*)(\d{1,2})\D{0,18}(\d+(?:[.,]\d+)?)\s*(?:п\.?\s*м|м\b|кг|т\b)", blob, re.I):
        diam = int(m.group(1))
        val = float(m.group(2).replace(",", "."))
        tail = m.group(0).lower()
        if diam in REBAR_KG_PER_M:
            rebar_hits.append({"diam_mm": diam, "raw_val": val, "raw_unit": "кг" if "кг" in tail else ("т" if "т" in tail else "п.м.")})

    # No synthetic stair rebar preset when file rows are absent

    m_grade = re.search(r"\b([ВB]\s*(?:15|20|22[.,]5|25|30|35))\b", blob, re.I)
    concrete_grade = m_grade.group(1).upper().replace("B", "В").replace(" ", "") if m_grade else "В25"
    return {
        "agent": "ZHUK",
        "is_kzh": is_kzh,
        "concrete_grade": concrete_grade,
        "concrete_m3_raw": round(concrete_m3, 2),
        "rebar_hits": rebar_hits,
    }

def _turtle_verify_between(zhuk: dict, scale: str) -> dict:
    items = []
    total_steel_kg = 0.0
    for h in zhuk["rebar_hits"]:
        d = h["diam_mm"]
        kg_m = REBAR_KG_PER_M.get(d, round(0.006165 * d * d, 3))
        if h["raw_unit"] == "кг":
            kg = h["raw_val"]
            meters = round(kg / kg_m, 1)
        elif h["raw_unit"] == "т":
            kg = h["raw_val"] * 1000.0
            meters = round(kg / kg_m, 1)
        else:
            meters = h["raw_val"]
            kg = meters * kg_m
        kg = round(kg, 1)
        total_steel_kg += kg
        items.append({"diam_mm": d, "length_m": meters, "kg_per_m": kg_m, "mass_kg": kg})

    vol = max(0.2, float(zhuk["concrete_m3_raw"]))
    ratio = round(total_steel_kg / vol, 1)
    cal = get_calibration()
    verdict = "PASS_KZH_NORM" if cal["rebar_ratio_min"] <= ratio <= cal["rebar_ratio_max"] else "CHECK_REINFORCEMENT_RATIO"
    return {
        "agent": "TURTLE_BRIDGE",
        "scale": scale,
        "verdict": verdict,
        "concrete_m3": round(vol, 2),
        "total_steel_kg": round(total_steel_kg, 1),
        "kg_per_m3": ratio,
        "rebar_spec": items,
    }

def _triton_compute_materials(zhuk: dict, turtle: dict) -> dict:
    cal = get_calibration()
    concrete_order_m3 = round(turtle["concrete_m3"] * (1.0 + cal["concrete_reserve_pct"] / 100.0), 2)
    rebar_order_kg = round(turtle["total_steel_kg"] * (1.0 + cal["rebar_reserve_pct"] / 100.0), 1)
    formwork_m2 = round(turtle["concrete_m3"] * cal["formwork_k_per_m3"], 1)
    wire_kg = round(max(2.5, rebar_order_kg * 0.015), 1)
    spacers_pcs = int(max(40, round(formwork_m2 * 6)))

    concrete_rub = round(concrete_order_m3 * 7400)
    rebar_rub = round(rebar_order_kg * 78)
    formwork_rub = round(formwork_m2 * 2450)
    works_rub = round(turtle["concrete_m3"] * 19500)
    total_rub = concrete_rub + rebar_rub + formwork_rub + works_rub

    return {
        "agent": "TRITON",
        "concrete_order_m3": concrete_order_m3,
        "rebar_order_kg": rebar_order_kg,
        "formwork_m2": formwork_m2,
        "binding_wire_kg": wire_kg,
        "spacers_pcs": spacers_pcs,
        "estimate_rub": total_rub,
        "rows": [
            {"zone": "1. Опалубка / конструкция по объекту", "material": f"Ламинированная фанера 18 мм + стойки + фиксаторы ({spacers_pcs} шт.)", "qty": formwork_m2, "unit": "м2", "sum_rub": formwork_rub},
            {"zone": "2. Армирование (А500С / А240)", "material": f"Арматура с запасом 5% на нахлёсты + вязальная проволока {wire_kg} кг", "qty": rebar_order_kg, "unit": "кг", "sum_rub": rebar_rub},
            {"zone": f"3. Бетонирование ({zhuk['concrete_grade']})", "material": f"Товарный бетон {zhuk['concrete_grade']} F150 W6 (+3% запас)", "qty": concrete_order_m3, "unit": "м3", "sum_rub": concrete_rub},
            {"zone": "4. Монолитные работы и уход", "material": "Вязка каркасов, вибрирование, уход за бетоном, распалубка", "qty": turtle["concrete_m3"], "unit": "м3", "sum_rub": works_rub},
        ],
    }

async def run_always_on_engine(profile_id: int, client_name: str, lines: list[str], note: str, scale: str = "1:25") -> dict:
    zhuk = await asyncio.to_thread(_zhuk_parse_kzh, lines, note)
    turtle = await asyncio.to_thread(_turtle_verify_between, zhuk, scale)
    triton = await asyncio.to_thread(_triton_compute_materials, zhuk, turtle)

    stages = [
        f"Этап 1. Разметка осей и монтаж опалубки ({triton['formwork_m2']} м², масштаб {scale})",
        f"Этап 2. Вязка арматурного каркаса ({triton['rebar_order_kg']} кг, {turtle['kg_per_m3']} кг/м³, проволока {triton['binding_wire_kg']} кг)",
        f"Этап 3. Приёмка и заливка бетона {zhuk['concrete_grade']} ({triton['concrete_order_m3']} м³) с глубинным вибратором",
        "Этап 4. Набор прочности, распалубка и исполнительная проверка Черепахи",
    ]

    def _teach_yozhik_and_bot():
        KeyChangeAuditLog.objects.create(
            action="BOT_TRAINED_ZHUK_TURTLE_TRITON",
            canonical_key=f"CLIENT-{profile_id}",
            old_alias=f"KZH:{zhuk['is_kzh']} | {zhuk['concrete_grade']} {triton['concrete_order_m3']}m3 | STEEL:{triton['rebar_order_kg']}kg",
            new_alias=f"TOTAL:{triton['estimate_rub']} RUB | {turtle['verdict']}",
            scope="bot_training",
        )

    await asyncio.to_thread(_teach_yozhik_and_bot)
    return {
        "engine_status": "ALWAYS_ON",
        "zhuk": zhuk,
        "turtle": turtle,
        "triton": triton,
        "yozhik_stages": stages,
        "bot_trained": True,
    }
