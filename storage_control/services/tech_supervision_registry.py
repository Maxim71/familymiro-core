from django.db.models import Count
from storage_control.models import PurchaseRequest, TechSupervisionRule


def get_project_registry_rows(project_code: str, compass: dict) -> list[dict]:
    """
    Берёт тома РД и нормативные правила из Базы Данных строго для текущего объекта
    и возвращает список словарей для передачи в HTML-шаблон.
    """
    DocModel = PurchaseRequest._meta.get_field("document").related_model

    # 1. Изолируем выборку строго по текущему объекту строительства (а не глобально)
    docs_qs = (
        DocModel.objects.filter(title__icontains=project_code)
        .annotate(items_count=Count("purchase_requests"))
        .order_by("title")
    )

    # 2. Загружаем актуальные правила Технадзора из Базы Данных
    db_rules = list(TechSupervisionRule.objects.filter(is_active=True))
    default_rule = next((r for r in db_rules if not r.keywords.strip()), None)

    axes_label = f"Оси {compass.get('axes', '—')} ({compass.get('min_z', '')}..{compass.get('max_z', '')})"
    registry_rows: list[dict] = []

    # 3. Формируем чистый список словарей
    for doc in docs_qs:
        title_upper = (doc.title or "").upper()
        matched_rule = default_rule

        for rule in db_rules:
            keys = [k.strip().upper() for k in rule.keywords.split(",") if k.strip()]
            if keys and any(k in title_upper for k in keys):
                matched_rule = rule
                break

        registry_rows.append({
            "tome_id": doc.id,
            "tome": doc.title,
            "items_count": doc.items_count,
            "axes": axes_label,
            "exec_docs": matched_rule.exec_docs if matched_rule else "",
            "proto": matched_rule.test_protocols if matched_rule else "",
            "journals": matched_rule.journals if matched_rule else "",
            "legal_basis": matched_rule.legal_basis if matched_rule else "",
        })

    return registry_rows
