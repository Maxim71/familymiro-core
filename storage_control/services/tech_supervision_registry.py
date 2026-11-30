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


def get_wagon8_full_package(project_code: str, compass: dict, doc_id=None) -> dict:
    from storage_control.models import PurchaseRequest
    DocModel = PurchaseRequest._meta.get_field("document").related_model
    all_proj_docs = list(DocModel.objects.filter(title__icontains=project_code).order_by("title"))
    avail_docs, seen_t = [], set()
    for d in all_proj_docs:
        if d.title not in seen_t:
            seen_t.add(d.title)
            avail_docs.append({"id": d.id, "title": d.title})
    reg_rows = get_project_registry_rows(project_code=project_code, compass=compass)
    items_qs = PurchaseRequest.objects.select_related("document").filter(document__title__icontains=project_code)
    if doc_id and str(doc_id).isdigit():
        did = int(doc_id)
        reg_rows = [r for r in reg_rows if r.get("tome_id") == did]
        items_qs = items_qs.filter(document_id=did)
    items_qs = items_qs.order_by("id")[:50]
    axes_def = f"Оси {compass.get('axes', '1–12 / А–Б')}"
    ojr_rows, jvk_rows = [], []
    for idx, it in enumerate(items_qs, 1):
        loc = it.floor_info if (it.floor_info and len(it.floor_info) > 2) else axes_def
        tome_name = it.document.title if it.document else project_code
        ojr_rows.append({"num": idx, "work": f"Монтаж / устройство: {it.material_name}", "qty": f"{it.required_qty} {it.unit}", "loc": loc, "tome": tome_name})
        jvk_rows.append({"num": idx, "mat": it.material_name, "qty": f"{it.required_qty} {it.unit}", "tome": tome_name, "doc_cert": "Паспорт качества / Сертификат СОТС + УПД", "verdict": "Годен к применению (СП 48.13330)"})
    return {"reg_rows": reg_rows, "ojr_rows": ojr_rows, "jvk_rows": jvk_rows, "avail_docs": avail_docs}


def filter_current_project_docs(request, doc_model):
    qs = doc_model.objects.all().order_by("title")
    p = (request.GET.get("project") or request.session.get("active_project") or "24.0454").strip()
    scoped = qs.filter(title__icontains=p)
    return p, (scoped if (request.GET.get("project") or scoped.exists()) else qs)
