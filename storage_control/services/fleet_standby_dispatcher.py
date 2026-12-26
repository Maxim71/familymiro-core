import pathlib
from storage_control.models import KeyChangeAuditLog, PortalComposerProfile
from storage_control.ops_models import ObjectStageEvent
from storage_control.services.eternity_vault import is_object_archived

WAGON_TASKS = [
    (1, "Вход и разбор РД", "Извлечение строк, марок, отметок и отделение штампа"),
    (2, "Склад и ТМЦ", "Формирование ведомости материалов без чужих остатков"),
    (3, "Участок прораба", "Подготовка узлов и плана закупки по поставщикам"),
    (4, "Черепаха / геометрия", "Сверка масштаба, объёмов и пропусков чертежа"),
    (5, "Тритон / расчёт", "Расчёт заказных объёмов с нормативными запасами"),
    (6, "Ёжик / график", "Построение этапов работ (факт = 0% до подтверждения КП)"),
    (7, "Сокол / контроль", "Открытие слотов фото-приёмки скрытых узлов"),
    (8, "Жук / оповещения", "Отправка сигнала менеджеру проекта и в очередь бота"),
    (9, "Кабинет и ИД", "Выпуск подписанной ссылки и заготовки шапки АОСР"),
]

def get_active_open_profiles():
    return [
        p for p in PortalComposerProfile.objects.order_by("-id")[:100]
        if not is_object_archived(p.id)
    ]

def get_fleet_state() -> dict:
    open_list = get_active_open_profiles()
    if not open_list:
        KeyChangeAuditLog.objects.update_or_create(
            scope="engine_cascade",
            canonical_key="ACTIVE_ENGINE_TARGET",
            defaults={
                "action": "CASCADE_STANDBY",
                "old_alias": "0",
                "new_alias": "Ожидание нового проекта (все прошлые закрыты)",
            },
        )
        return {"mode": "STANDBY", "active_id": 0, "open_count": 0, "wagons": []}

    top = open_list[0]
    events = list(
        ObjectStageEvent.objects.filter(
            client_id=top.id,
            stage_action__startswith="WAGON_",
        ).order_by("id")
    )
    return {
        "mode": "ACTIVE",
        "active_id": top.id,
        "open_count": len(open_list),
        "wagons": [{"action": e.stage_action, "note": e.note} for e in events],
    }

def launch_all_wagons_sequentially(client_id: int, project_name: str) -> list[dict]:
    cid = int(client_id)
    KeyChangeAuditLog.objects.update_or_create(
        scope="engine_cascade",
        canonical_key="ACTIVE_ENGINE_TARGET",
        defaults={
            "action": "CASCADE_NEW_PROJECT",
            "old_alias": str(cid),
            "new_alias": (project_name or f"Объект #{cid}")[:120],
        },
    )
    done = []
    for num, title, task in WAGON_TASKS:
        note = f"Вагон {num} ({title}): {task} — {project_name[:50]}"
        ObjectStageEvent.objects.create(
            client_id=cid,
            stage_action=f"WAGON_{num}_READY",
            note=note[:240],
            actor="fleet_dispatcher",
        )
        done.append({"wagon": num, "title": title, "task": task})
    return done
