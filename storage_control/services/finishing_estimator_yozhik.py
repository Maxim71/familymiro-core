from datetime import datetime
from storage_control.models import KeyChangeAuditLog

REGION_COEFFS = {
    "TULA": {"title": "Тула и Тульская область (коммерч. индекс ТЕР-71)", "mult": 1.48},
    "MOSCOW": {"title": "Москва и МО (коммерч. индекс ТСН)", "mult": 1.82},
    "CFO": {"title": "ЦФО / Регионы РФ", "mult": 1.38},
}

def detect_region_code(text: str) -> str:
    low = (text or "").lower()
    if any(k in low for k in ("моск", "мск", "подмоск", "химки", "одинц", "подольск")):
        return "MOSCOW"
    if any(k in low for k in ("тул", "новомоск", "щекин", "алексин", "узлов", "71")):
        return "TULA"
    return "TULA"

def build_house_finishing_kp(area_m2: float = 90.0, client_name: str = "Объект", save_to_db: bool = True, region: str = "") -> dict:
    reg_code = region.upper() if region.upper() in REGION_COEFFS else detect_region_code(client_name)
    reg = REGION_COEFFS[reg_code]
    k = reg["mult"]

    walls_m2 = round(area_m2 * 2.7, 1)
    wet_m2 = round(area_m2 * 0.22, 1)
    slopes_lm = round(area_m2 * 0.58, 1)
    sills_cnt = max(4, round(area_m2 / 8.2))

    raw_rows = [
        ("0. Подготовка и защита", "Укрытие проёмов, грунтовка, вынос мусора, разметка", "Оргалит, плёнка 150 мкм, грунт", area_m2, "м2", 180),
        ("1. Выравнивание и стены", "Штукатурка по маякам, шпаклёвка, обои/покраска", "Смесь гипсовая, сетка 5х5, обои/краска", walls_m2, "м2", 1320),
        ("2. Полы под ключ", "Нивелир-масса, подложка, укладка SPC/ламината, плинтус", "Кварцвинил SPC 42 кл., подложка, плинтус", area_m2, "м2", 950),
        ("3. Санузел и душевая", "Гидроизоляция 2 слоя, облицовка керамогранитом, затирка", "Керамогранит 60х60/120х60, клей C2TE S1", wet_m2, "м2", 2450),
        ("4. Откосы и подоконники", "Утепление откосов, монтаж подоконников с герметизацией", "Подоконники Danke/Moeller, сэндвич-панель", sills_cnt, "шт.", 3600),
        ("5. Инженерный и IT-контроль", "Технадзор прораба, фото-фиксация Сокол, гарантия 24 мес.", "Цифровой паспорт объекта + страховка 10%", 1.0, "компл.", 38000),
    ]

    rows = []
    total_rub = 0.0
    for zone, work, mat, qty, unit, base_rate in raw_rows:
        rate = round(base_rate * k) if unit != "компл." else round(base_rate * (area_m2 / 90.0))
        s = round(qty * rate)
        total_rub += s
        rows.append({"zone": zone, "work": work, "material": mat, "qty": qty, "unit": unit, "rate_rub": rate, "sum_rub": s})

    split = {
        "masters_fot_rub": round(total_rub * 0.42),
        "prorab_rub": round(total_rub * 0.11),
        "it_architect_rub": round(total_rub * 0.08),
        "company_margin_rub": round(total_rub * 0.14),
        "materials_reserve_rub": round(total_rub * 0.25),
    }

    if save_to_db:
        KeyChangeAuditLog.objects.create(action="COMMERCIAL_KP_BUILT", canonical_key=client_name[:40], old_alias=reg_code, new_alias=f"TOTAL:{total_rub:.0f}", scope="kp_engine")

    return {
        "client_name": client_name,
        "region_code": reg_code,
        "region_title": reg["title"],
        "area_m2": area_m2,
        "walls_m2": walls_m2,
        "slopes_lm": slopes_lm,
        "total_rub": total_rub,
        "profit_split": split,
        "rows": rows,
        "generated_at": datetime.now().strftime("%d.%m.%Y %H:%M"),
    }
