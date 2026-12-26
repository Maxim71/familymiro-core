import asyncio, re
from storage_control.services.turtle_geometry_auditor import audit_building_geometry
from storage_control.services.finishing_estimator_yozhik import build_house_finishing_kp
from storage_control.services.dag_montecarlo_engine import run_yozhik_dag_montecarlo

def detect_entity_and_services(client_name: str, user_note: str, area_m2: float) -> dict:
    blob = f"{client_name} {user_note}".upper()
    if any(k in blob for k in ("ОАО", "ПАО", "АО ", "«АО", "ГОСЗАКАЗ", "ЗАСТРОЙЩИК")):
        entity = "OAO_CORP"
        entity_title = "ОАО / АО (Крупный корпоративный заказчик / Застройщик)"
        services = ["ГАСН (Госстройнадзор)", "МЧС (Пожарный надзор)", "Стройконтроль заказчика", "ЭДО (Диадок/СБИС) + 1С"]
        package_form = "Пакет ПТО №344/пр (АОСР, АООК, ОЖР, Исполнительные схемы) + КС-2/КС-3 + Счёт-фактура НДС"
    elif any(k in blob for k in ("ООО", "ОБЩЕСТВО С ОГРАНИЧЕННОЙ", "ГЕНПОДРЯД", "ИНН")) or area_m2 >= 200:
        entity = "OOO_B2B"
        entity_title = "ООО / Коммерческий генподрядчик"
        services = ["ГАСН (при реконструкции/капремонте)", "МЧС (сертификаты EI60)", "Технадзор", "Бухгалтерия ЭДО"]
        package_form = "Договор подряда B2B + УПД + КС-2/КС-3 + Реестр ИД и сертификатов + Накладные М-15"
    elif any(k in blob for k in ("ИП ", "ИНДИВИДУАЛЬНЫЙ ПРЕДПРИНИМАТЕЛЬ")):
        entity = "IP_B2B"
        entity_title = "ИП (Индивидуальный предприниматель)"
        services = ["Пожарный инспектор (МЧС)", "Управляющая компания ТЦ/БЦ"]
        package_form = "Договор с ИП + Счёт + УПД (УСН) + Акт выполненных работ + Паспорта материалов"
    else:
        entity = "INDIVIDUAL"
        entity_title = "Физическое лицо (Частный заказчик)"
        services = ["Внутренний технадзор Бронепоезда (Сокол + Черепаха)"]
        package_form = "Договор подряда + Поэтапное КП (35/30/25%) + Страховой резерв 10% + Фото-акты"

    return {
        "entity_code": entity,
        "entity_title": entity_title,
        "regulatory_services": services,
        "package_form": package_form,
    }

async def run_parallel_enterprise_analysis(client_name: str, user_note: str, claimed_floor: float, claimed_walls: float, height: float) -> dict:
    # Parallel execution of 4 independent engines via asyncio.gather
    t_entity = asyncio.to_thread(detect_entity_and_services, client_name, user_note, claimed_floor)
    t_geo = asyncio.to_thread(audit_building_geometry, claimed_floor_m2=claimed_floor, claimed_walls_m2=claimed_walls, ceiling_height_m=height)
    t_kp = asyncio.to_thread(build_house_finishing_kp, area_m2=claimed_floor, client_name=client_name, save_to_db=False)
    t_dag = asyncio.to_thread(run_yozhik_dag_montecarlo, brigade="BRIGADE-01", area_m2=claimed_floor, deadline_days=max(28.0, round(claimed_floor * 0.34, 1)), n_sims=1000)

    entity_info, geo, kp, dag = await asyncio.gather(t_entity, t_geo, t_kp, t_dag)
    return {
        "client_name": client_name,
        "entity": entity_info,
        "geometry": geo,
        "estimate_rub": round(kp["total_rub"]),
        "dag_prob_pct": dag["prob_on_time_pct"],
        "p50_days": dag["p50_total_days"],
    }
