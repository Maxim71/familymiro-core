from storage_control.services.turtle_geometry_auditor import audit_building_geometry
from storage_control.services.finishing_estimator_yozhik import build_house_finishing_kp
from storage_control.services.dag_montecarlo_engine import run_yozhik_dag_montecarlo

def explain_for_customer(client_name: str, claimed_floor: float = 90.0, claimed_walls: float = 270.0, height: float = 2.85, part_len: float = 11.5) -> dict:
    geo = audit_building_geometry(claimed_floor_m2=claimed_floor, claimed_walls_m2=claimed_walls, ceiling_height_m=height)
    ex = geo["turtle_exact"]
    part_walls = round(part_len * height * 2.0, 2)
    net_walls = round(ex["walls_net_m2"] + part_walls, 2)
    diff_walls = round(net_walls - claimed_walls, 2)

    kp = build_house_finishing_kp(area_m2=ex["floor_m2"], client_name=client_name, save_to_db=False)
    sim = run_yozhik_dag_montecarlo(brigade="BRIGADE-01", area_m2=ex["floor_m2"], deadline_days=max(28.0, round(ex["floor_m2"] * 0.34, 1)), n_sims=1000)

    saved_rub = abs(round(diff_walls * 1450)) if diff_walls < 0 else 0
    if diff_walls < 0:
        geo_story = (
            f"Мы с Черепахой перепроверили ваши размеры: вы указали {claimed_walls:.0f} м² стен, "
            f"но после точного замера помещений при высоте {height} м, вычета окон и дверей ({ex['openings_deducted_m2']} м²) "
            f"и учёта перегородок с двух сторон (+{part_walls} м²) реальная площадь составила {net_walls} м². "
            f"Мы убрали лишние {abs(diff_walls)} м² — ваша экономия на работах и смесях составила около {saved_rub:,} ₽!"
        )
    else:
        geo_story = (
            f"Мы перепроверили геометрию при высоте потолков {height} м: с учётом двусторонней штукатурки "
            f"перегородок (+{part_walls} м²) точный объём стен составил {net_walls} м² — теперь смеси хватит ровно до конца без докупок."
        )

    human_message = (
        f"Здравствуйте, {client_name}! На связи Ёжик-помощник и инженерный контроль Черепаха.\n\n"
        f"1. Проверка размеров: {geo_story}\n"
        f"2. Откосы и проёмы: мы отдельно учли {ex['slopes_lm']} п.м. откосов на окнах и дверях, чтобы не было скрытых доплат.\n"
        f"3. Бюджет и защита: итоговая смета по ведомости — {kp['total_rub']:,.0f} ₽. Из них 10% ({round(kp['total_rub']*0.1):,} ₽) "
        f"замораживаются в вашем страховочном резерве и выплачиваются только после того, как вы примете все работы без замечаний.\n"
        f"4. Сроки: по 1 000 сценариям графика вероятность сдачи в срок ({sim['p50_total_days']}–{sim['p90_total_days']} дн.) составляет {sim['prob_on_time_pct']}%."
    )

    return {
        "client": client_name,
        "verdict": geo["verdict"],
        "claimed_walls_m2": claimed_walls,
        "verified_walls_m2": net_walls,
        "verified_floor_m2": ex["floor_m2"],
        "slopes_lm": ex["slopes_lm"],
        "total_rub": round(kp["total_rub"]),
        "saved_rub": saved_rub,
        "prob_pct": sim["prob_on_time_pct"],
        "human_message": human_message,
    }
