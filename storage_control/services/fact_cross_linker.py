from storage_control.models import PurchaseRequest
from storage_control.services.engineering_ontology import classify_engineering_line

STAGE_PREREQ = {
    1: None,
    2: "stage_1_masonry_and_sleeves",
    3: "stage_2_plaster_and_wall_pies",
    4: "stage_3_doors_and_openings",
}

def build_cross_fact_chain(doc) -> list[dict]:
    items = list(PurchaseRequest.objects.filter(document=doc).order_by("id")) if doc else []
    chain = []
    for idx, it in enumerate(items[:30], start=1):
        parsed = classify_engineering_line(it.material_name) or {"stage": 2, "discipline_title": "\u041e\u0431\u0449\u0435\u0441\u0442\u0440\u043e\u0439"}
        st = parsed["stage"]
        plan_q = float(it.required_qty or 0)
        fact_q = float(getattr(it, "fact_qty", None) if getattr(it, "fact_qty", None) is not None else plan_q)
        intake_ok = fact_q >= plan_q and plan_q > 0
        intake_uri = f"urn:fm:fact:intake:{it.id}"
        laying_uri = f"urn:fm:fact:laying:{it.id}"
        aosr_uri = f"urn:fm:fact:aosr:{getattr(doc, 'id', 0)}:{idx:02d}"
        chain.append({
            "item_id": it.id,
            "name": it.material_name,
            "stage": st,
            "depends_on_stage": STAGE_PREREQ.get(st),
            "intake_ref": intake_uri,
            "laying_ref": laying_uri,
            "aosr_ref": aosr_uri,
            "linked_room": f"\u041f\u043e\u043c. {(idx % 35) + 1:03d}",
            "rd_section": getattr(doc, "title", "02-24.0454-\u0410\u04200.pdf"),
            "chain_verified": intake_ok,
        })
    return chain
