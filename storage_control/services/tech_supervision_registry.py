import json, os, re
from django.conf import settings

DEFAULT_ID_RULES = {
    "legal_basis": "Приказ Минстроя РФ № 344/пр · СП 48.13330",
    "base_exec": "Исполнительная схема РД + АОСР + Фото «до/после»",
    "base_journals": "Общий журнал работ (ОЖР) + Журнал входного контроля (ЖВК)",
    "disciplines": [
        {"keys": ["СКС", "АСУД", "СС"], "proto": "Протоколы испытаний линий Cat 5e/6 (TIA/EIA-568)"},
        {"keys": ["ПВ", "ОВ"], "proto": "Аэродинамика, подпор ДП/ДУ и огнезащита EI30/120"},
        {"keys": ["КЖ", "КМ"], "proto": "Протоколы прочности бетона B25, УЗК швов и геодезия"},
        {"keys": ["ГП", "НВ", "ЭН"], "proto": "Протокол плотности Купл≥0,95 и гидроиспытания"}
    ],
    "fallback_proto": "Пожарные сертификаты КМ0/КМ1 и приёмка помещений"
}

def load_id_rules() -> dict:
    from storage_control.models import TechSupervisionRule
    db_rules = list(TechSupervisionRule.objects.filter(is_active=True))
    if db_rules:
        def_r = next((x for x in db_rules if not x.keywords.strip()), db_rules)
        return {"legal_basis": def_r.legal_basis, "base_exec": def_r.exec_docs, "base_journals": def_r.journals, "fallback_proto": def_r.test_protocols, "disciplines": [{"keys": [k.strip().upper() for k in x.keywords.split(",") if k.strip()], "proto": x.test_protocols} for x in db_rules if x.keywords.strip()]}
    cfg_path = os.path.join(settings.MEDIA_ROOT, "id_rules_override.json")
    if os.path.exists(cfg_path):
        try:
            custom = json.load(open(cfg_path, encoding="utf-8"))
            merged = dict(DEFAULT_ID_RULES)
            merged.update(custom)
            return merged
        except Exception:
            pass
    return DEFAULT_ID_RULES

def filter_current_project_docs(request, doc_model):
    qs = doc_model.objects.all().order_by("title")
    doc_id = request.GET.get("doc_id") or request.session.get("active_doc_id")
    project_code = (request.GET.get("project") or request.session.get("active_project") or "").strip()
    if not project_code and doc_id:
        ref = qs.filter(id=doc_id).first()
        if ref:
            m = re.search(r'(\d{2}\.\d{4})', ref.title or "")
            if m:
                project_code = m.group(1)
    if not project_code:
        for d in qs:
            m = re.search(r'(\d{2}\.\d{4})', d.title or "")
            if m:
                project_code = m.group(1)
                break
    if project_code:
        scoped = qs.filter(title__icontains=project_code)
        if scoped.exists():
            return project_code, scoped
    return project_code or "Текущий объект", qs

def build_project_id_registry(request, doc_model, purchase_model, compass: dict) -> dict:
    rules = load_id_rules()
    project_code, scoped_docs = filter_current_project_docs(request, doc_model)
    rows = []
    for d_obj in scoped_docs:
        t_up = (d_obj.title or "").upper()
        cnt_p = purchase_model.objects.filter(document=d_obj).count()
        proto = rules["fallback_proto"]
        for rule in rules["disciplines"]:
            if any(k in t_up for k in rule["keys"]):
                proto = rule["proto"]
                break
        rows.append({
            "tome": d_obj.title,
            "cnt": cnt_p,
            "axes": f"Оси {compass.get('axes', '')} ({compass.get('min_z', '')}..{compass.get('max_z', '')})",
            "exec_docs": f"{rules['base_exec']} ({rules['legal_basis']})",
            "proto": proto,
            "journals": rules["base_journals"],
        })
    return {"project_code": project_code, "legal_basis": rules["legal_basis"], "rows": rows}
