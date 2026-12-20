from storage_control.models import PurchaseRequest
from storage_control.services.turtle_ninja_tracer import trace_turtle_ninja_pools

MEP_WORDS = (
    "\u0432\u0435\u043d\u0442\u0438\u043b",
    "\u0432\u043e\u0437\u0434\u0443\u0445\u043e\u0432\u043e\u0434",
    "\u043a\u0430\u043d\u0430\u043b\u0438\u0437",
    "\u0432\u043e\u0434\u043e\u043f\u0440\u043e\u0432",
    "\u043e\u0442\u043e\u043f\u043b\u0435\u043d",
    "\u043a\u0430\u0431\u0435\u043b",
    "\u044d\u043b\u0435\u043a\u0442\u0440",
)

FM_SCHEMA_DOCS = {
    "agents": {"uri": "fm:agents", "type": "Array<AgentNode>", "title": "\u0418\u0441\u043f\u043e\u043b\u043d\u0438\u0442\u0435\u043b\u0438 \u0438 \u0431\u0440\u0438\u0433\u0430\u0434\u044b (4 \u043a\u043e\u043d\u0442\u0443\u0440\u0430)", "desc": "\u041e\u043f\u0440\u0435\u0434\u0435\u043b\u044f\u0435\u0442 4 \u0441\u0442\u0440\u043e\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0445 \u0437\u0432\u0435\u043d\u0430.", "example": '[{"id": "agent-1", "role": "masonry_lintels"}]'},
    "eventFeed": {"uri": "fm:eventFeed", "type": "Array<DomainEvent>", "title": "\u0416\u0438\u0432\u0430\u044f \u043b\u0435\u043d\u0442\u0430 \u0441\u043e\u0431\u044b\u0442\u0438\u0439 \u0441\u0442\u0440\u043e\u0439\u043a\u0438", "desc": "\u041f\u043e\u0442\u043e\u043a \u0444\u0430\u043a\u0442\u043e\u0432 \u043f\u0440\u0438\u0451\u043c\u043a\u0438 \u0412\u0430\u0433\u043e\u043d\u0430 2 \u0438 \u0430\u043a\u0442\u043e\u0432 \u0412\u0430\u0433\u043e\u043d\u0430 9.", "example": '[{"event": "WAGON2_INTAKE", "delta": 0}]'},
    "characteristics": {"uri": "fm:characteristics", "type": "Array<MaterialSpec>", "title": "\u0421\u043f\u0435\u0446\u0438\u0444\u0438\u043a\u0430\u0446\u0438\u044f \u043c\u0430\u0442\u0435\u0440\u0438\u0430\u043b\u043e\u0432", "desc": "\u041e\u0447\u0438\u0449\u0435\u043d\u043d\u044b\u0435 \u043e\u043d\u0442\u043e\u043b\u043e\u0433\u0438\u0435\u0439 \u043f\u043e\u0437\u0438\u0446\u0438\u0438 \u0441 \u0438\u0441\u0442\u0438\u043d\u043d\u044b\u043c \u043a\u043e\u043b\u0438\u0447\u0435\u0441\u0442\u0432\u043e\u043c.", "example": '[{"name": "D-4 EI60", "fm:planQty": 2.0}]'},
    "cost": {"uri": "fm:cost", "type": "MonetaryAmount", "title": "\u0421\u043c\u0435\u0442\u043d\u0430\u044f \u0438 \u0444\u0430\u043a\u0442\u0438\u0447\u0435\u0441\u043a\u0430\u044f \u0441\u0442\u043e\u0438\u043c\u043e\u0441\u0442\u044c", "desc": "\u0420\u0430\u0441\u0447\u0451\u0442 \u0431\u044e\u0434\u0436\u0435\u0442\u0430 \u0438 \u043a\u043e\u043d\u0442\u0440\u043e\u043b\u044c \u043b\u0438\u043c\u0438\u0442\u043e\u0432 \u0437\u0430\u043a\u0443\u043f\u043a\u0438.", "example": '{"currency": "RUB", "planned": 480000}'},
    "cube": {"uri": "fm:cube", "type": "TransparentContainerCube", "title": "\u041f\u0440\u043e\u0437\u0440\u0430\u0447\u043d\u044b\u0439 \u041a\u0443\u0431 \u043a\u043e\u043d\u0442\u0435\u0439\u043d\u0435\u0440\u0438\u0437\u0430\u0446\u0438\u0438 (\u0422\u0438\u043f\u044b + \u041e\u0431\u044a\u0435\u043a\u0442\u044b)", "desc": "\u0418\u0437\u043e\u043b\u0438\u0440\u043e\u0432\u0430\u043d\u043d\u044b\u0439 \u043a\u043e\u043d\u0442\u0435\u0439\u043d\u0435\u0440 \u043e\u0431\u044a\u0435\u043a\u0442\u0430: \u0422\u0438\u043f\u044b (1-5) + \u041e\u0431\u044a\u0435\u043a\u0442\u044b + \u0410\u0433\u0435\u043d\u0442\u044b + \u0421\u043c\u0435\u0442\u0430 \u0432 Docker/JSON-LD.", "example": '{"@type": "fm:TransparentCube", "types": ["Type1..5"], "objects": "fm:characteristics"}'},
    "deadline": {"uri": "fm:deadline", "type": "ISO8601DateTime", "title": "\u041a\u043e\u043d\u0442\u0440\u043e\u043b\u044c\u043d\u044b\u0439 \u0441\u0440\u043e\u043a \u0438 \u0433\u0440\u0430\u0444\u0438\u043a \u044d\u0442\u0430\u043f\u043e\u0432", "desc": "\u0414\u0435\u0434\u043b\u0430\u0439\u043d\u044b \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438 \u0438 \u0441\u0434\u0430\u0447\u0438 \u044d\u0442\u0430\u043f\u043e\u0432 1-4.", "example": '"2026-12-25T18:00:00+03:00"'},
}


def resolve_smart_agents(chars: list[dict], event_feed: list[dict]) -> list[dict]:
    has_intake = any(c.get("fm:factQty", 0) > 0 for c in chars)
    has_doors = any("\u0434\u0432\u0435\u0440" in (c.get("name") or "").lower() or "\u0434-" in (c.get("name") or "").lower() for c in chars)
    has_masonry = any("\u043f\u0440-" in (c.get("name") or "").lower() or "\u043f\u0435\u0440\u0435\u043c\u044b\u0447" in (c.get("name") or "").lower() for c in chars)
    return [
        {"@id": "urn:fm:agent:1", "id": "agent-1", "role": "masonry_lintels", "dependsOnEvent": None, "botState": "ACTIVE" if (has_intake and has_masonry) else ("READY" if has_intake else "WAITING_INTAKE"), "botBrief": "\u0427\u0438\u0442\u0430\u044e \u043f\u0440\u0438\u0451\u043c\u043a\u0443 \u043a\u043b\u0430\u0434\u043a\u0438 \u0438 \u043f\u0435\u0440\u0435\u043c\u044b\u0447\u0435\u043a"},
        {"@id": "urn:fm:agent:2", "id": "agent-2", "role": "plaster_prep", "dependsOnEvent": "urn:fm:agent:1", "botState": "ACTIVE" if has_intake else "BLOCKED_BY_DEPENDENCY", "botBrief": "\u0421\u0432\u0435\u0440\u044f\u044e \u0441\u043b\u043e\u0438 \u043f\u0438\u0440\u043e\u0433\u043e\u0432 1-5 \u043f\u043e\u0441\u043b\u0435 \u043a\u043b\u0430\u0434\u043a\u0438"},
        {"@id": "urn:fm:agent:3", "id": "agent-3", "role": "doors_windows", "dependsOnEvent": "urn:fm:agent:2", "botState": "ACTIVE" if (has_intake and has_doors) else "BLOCKED_BY_DEPENDENCY", "botBrief": "\u041a\u043e\u043d\u0442\u0440\u043e\u043b\u0438\u0440\u0443\u044e \u043f\u0440\u043e\u0451\u043c\u044b \u0438 \u0448\u0438\u043b\u044c\u0434\u044b EI60"},
        {"@id": "urn:fm:agent:4", "id": "agent-4", "role": "final_finishing", "dependsOnEvent": "urn:fm:agent:3", "botState": "STANDBY" if has_intake else "BLOCKED_BY_DEPENDENCY", "botBrief": "\u0413\u043e\u0442\u043e\u0432\u043b\u044e \u0444\u0438\u043d\u0438\u0448 \u0438 \u043f\u0435\u0440\u0435\u0434\u0430\u0447\u0443 \u0432 \u0410\u041e\u0421\u0420 344/\u043f\u0440"},
    ]

def build_finishing_jsonld_package(doc) -> dict:
    items = list(PurchaseRequest.objects.filter(document=doc).order_by("id"))
    pools = trace_turtle_ninja_pools(items)
    chars = []
    for r in items:
        low = (r.material_name or "").lower()
        if any(w in low for w in MEP_WORDS) or not any(k in low for k in ("\u0434\u0432\u0435\u0440", "\u0434-", "\u0448\u0442\u0443\u043a\u0430\u0442", "\u043a\u0440\u0430\u0441\u043a", "\u0448\u043f\u0430\u0442\u043b", "\u043f\u043b\u0438\u0442\u043a", "\u0433\u043a\u043b", "\u043f\u0435\u0440\u0435\u043c\u044b\u0447")):
            continue
        plan_q = float(r.required_qty or 0)
        fact_q = float(getattr(r, "fact_qty", None) if getattr(r, "fact_qty", None) is not None else plan_q)
        delta_q = round(fact_q - plan_q, 3)
        chars.append({
            "@id": f"urn:fm:item:{r.id}",
            "@type": "PropertyValue",
            "name": r.material_name,
            "qty": plan_q,
            "fm:planQty": plan_q,
            "fm:factQty": fact_q,
            "fm:deltaQty": delta_q,
            "fm:revision": "v1.1" if delta_q != 0 else "v1.0",
            "fm:isApproved": True,
            "unit": r.unit or "\u0448\u0442.",
        })
    return {
        "@context": {"@vocab": "https://schema.org", "fm": "https://familymiro.local"},
        "@id": f"urn:fm:doc:{getattr(doc, 'id', 0)}",
        "@type": "HowTo",
        "license": "MIT",
        "fm:documentId": getattr(doc, "id", None),
        "fm:excludeEngineeringNetworks": True,
        "fm:agents": resolve_smart_agents(chars, [{"event": "ONTOLOGY_SYNCED", "items": len(chars)}]),
        "step": [{"@type": "HowToStep", "position": 1, "name": "masonry_lintels"}, {"@type": "HowToStep", "position": 2, "name": "plaster_prep"}, {"@type": "HowToStep", "position": 3, "name": "doors_windows"}, {"@type": "HowToStep", "position": 4, "name": "final_finishing"}],
        "fm:installationSchedule": [
            {"@type": "HowToStep", "step": 1, "work": "masonry_lintels"},
            {"@type": "HowToStep", "step": 2, "work": "plaster_prep"},
            {"@type": "HowToStep", "step": 3, "work": "doors_windows"},
            {"@type": "HowToStep", "step": 4, "work": "final_finishing"},
        ],
        "fm:eventFeed": [{"event": "ONTOLOGY_SYNCED", "items": len(chars)}],
        "fm:characteristics": chars,
        "fm:wagon2QcChecklist": [{"db_id": c.get("id", 0), "name": c["name"], "qc_rule": "EI60 / GOST check"} for c in chars],
        "fm:sphereCubeVertices": [{"vertex": f"V{i+1}", "@id": c["@id"], "db_id": c.get("id", 0), "link": "Sphere<->Cube"} for i, c in enumerate(chars[:8])],
        "fm:ninjaPools": list(pools.values()) if isinstance(pools, dict) else list(pools),
        "fm:cost": {"currency": "RUB", "itemsCount": len(chars)},
        "fm:deadline": {"stage1": "2026-12-20", "stage4": "2026-12-30"},
    }

def query_assistant_bot(doc, query: str) -> dict:
    pkg = build_finishing_jsonld_package(doc)
    q = (query or "").strip().lower()
    hits = [c for c in pkg["fm:characteristics"] if not q or q in (c["name"] or "").lower()]
    return {"query": query, "count": len(hits), "matches": hits, "matched_items": hits, "package": pkg}
