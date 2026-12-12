import json, os, uuid
from datetime import datetime
from storage_control.models import PurchaseRequest

def load_fm_ontology_config() -> dict:
    path = os.path.join("config", "fm_ontology.json")
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return {"version": "1.6", "weights": {"tfidf": 0.55, "e5": 0.45}, "types": {}}

def register_tenant_schema(company_name: str) -> dict:
    os.makedirs("tenants", exist_ok=True)
    tid = f"tenant_{uuid.uuid4().hex[:8]}"
    schema = {
        "tenant_id": tid,
        "company": company_name.strip() or "\u041d\u043e\u0432\u044b\u0439 \u043f\u043e\u0434\u0440\u044f\u0434\u0447\u0438\u043a",
        "created_at": datetime.now().isoformat(),
        "ontology": load_fm_ontology_config(),
        "stage_status": "STAGE_2_WAREHOUSE_READY",
        "stop_lock_active": True,
    }
    with open(os.path.join("tenants", f"{tid}.json"), "w", encoding="utf-8") as f:
        json.dump(schema, f, ensure_ascii=False, indent=2)
    return schema

def build_funnel_and_auto_react(doc, tenant_id: str = "default", accept_now: bool = False) -> dict:
    items = list(PurchaseRequest.objects.filter(document=doc).order_by("id")) if doc else []
    if accept_now and items:
        for it in items:
            if hasattr(it, "fact_qty"):
                it.fact_qty = it.required_qty
                it.save(update_fields=["fact_qty"])
    plan_sum = round(sum(float(i.required_qty or 0) for i in items), 2)
    fact_sum = round(sum(float(getattr(i, "fact_qty", 0) or 0) for i in items), 2)
    accepted = fact_sum > 0 and len(items) > 0
    stop_lock = not accepted
    stage_status = "STAGE_3_SOKOL_AND_AOSR_UNLOCKED" if accepted else "STAGE_2_WAITING_WAREHOUSE"
    yozhik_digest = (
        f"\u0401\u0436\u0438\u043a [fm:1.6]: \u041c\u0430\u0442\u0435\u0440\u0438\u0430\u043b \u043f\u0440\u0438\u043d\u044f\u0442 ({fact_sum}/{plan_sum}). \u0421\u043e\u043a\u043e\u043b \u0431\u0434\u0438\u0442, \u0441\u0442\u043e\u043f-\u0437\u0430\u043c\u043e\u043a \u0441\u043d\u044f\u0442, \u0430\u043a\u0442\u044b \u0410\u041e\u0421\u0420 \u043e\u0442\u043a\u0440\u044b\u0442\u044b!"
        if accepted else
        f"\u0401\u0436\u0438\u043a [fm:1.6]: \u041e\u0436\u0438\u0434\u0430\u044e \u043f\u0440\u0438\u0451\u043c\u043a\u0443 \u0441\u043a\u043b\u0430\u0434\u0430 (\u041f\u043b\u0430\u043d\u043e\u0432\u044b\u0439 = {plan_sum})."
    )
    return {
        "tenant_id": tenant_id,
        "ontology_version": load_fm_ontology_config().get("version", "1.6"),
        "funnel_compact": f"\u041f\u043b\u0430\u043d\u043e\u0432\u044b\u0439 = {plan_sum} | \u041f\u0440\u0438\u043d\u044f\u0442\u043e = {fact_sum} ({len(items)} \u043f\u043e\u0437.)",
        "stop_lock_active": stop_lock,
        "sokol_watching": accepted,
        "stage_status": stage_status,
        "yozhik_summary": yozhik_digest,
        "checklist": [{"name": i.material_name[:60], "plan": float(i.required_qty or 0), "unit": i.unit or "\u0448\u0442."} for i in items[:8]],
    }
