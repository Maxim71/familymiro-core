from django.db import connection
from storage_control.services.brain_schema import ensure_brain_schema

def build_full_registry(doc_id: int) -> dict:
    """?????? ???? ???? ????????, ???? ????? ? ???? ???????? ?? ??. ?????? doc -> ?????? ??????."""
    ensure_brain_schema()
    with connection.cursor() as cur:
        cur.execute(
            """
            SELECT id, canonical_key, node_type, title, unit, plan_qty, fact_qty
            FROM bp_nodes
            WHERE doc_id = %s
            ORDER BY id ASC
            """,
            [int(doc_id)],
        )
        nodes = cur.fetchall()
        cur.execute(
            """
            SELECT id, event_type, source, add_to_journal, add_to_schedule, payload_json, created_at
            FROM bp_domain_events
            WHERE doc_id = %s
            ORDER BY id ASC
            """,
            [int(doc_id)],
        )
        events = cur.fetchall()

    materials = [n for n in nodes if n[2] == "material"]
    sched_nodes = [n for n in nodes if n[2] == "schedule_node"]
    journal_events = [e for e in events if int(e[3] or 0) == 1]

    if not materials and not sched_nodes and not journal_events:
        return {
            "doc_id": int(doc_id),
            "clean": True,
            "journals": {"OZR": [], "INCOMING": [], "SPECIAL": []},
            "acts": {"AVK": [], "AOSR": [], "AOOK": [], "KS2": [], "KS3": []},
            "schedules": {"GPR": [], "SUPPLY": [], "FINANCE": []},
        }

    deficit_count = sum(1 for m in materials if float(m[5] or 0) > float(m[6] or 0))
    act_status = "blocked_by_v2" if deficit_count > 0 else "ready"

    incoming = [
        {
            "title": m[3],
            "unit": m[4],
            "plan_qty": float(m[5] or 0),
            "fact_qty": float(m[6] or 0),
            "status": "accepted" if float(m[6] or 0) >= float(m[5] or 0) else "deficit",
        }
        for m in materials
    ]
    ozr = [
        {
            "event_id": e[0],
            "event_type": e[1],
            "source": e[2],
            "payload": e[5],
            "created_at": e[6],
        }
        for e in journal_events
    ]
    supply = [
        {
            "title": m[3],
            "unit": m[4],
            "need_qty": round(max(0.0, float(m[5] or 0) - float(m[6] or 0)), 3),
        }
        for m in materials
        if float(m[5] or 0) > float(m[6] or 0)
    ]
    gpr = [
        {
            "key": s[1],
            "title": s[3],
            "fact_qty": float(s[6] or 0),
            "relation": "LOGS_TO",
        }
        for s in sched_nodes
    ]

    return {
        "doc_id": int(doc_id),
        "clean": False,
        "journals": {
            "OZR": ozr,
            "INCOMING": incoming,
            "SPECIAL": list(ozr),
        },
        "acts": {
            "AVK": [{"count": len(incoming), "status": act_status}],
            "AOSR": [{"count": len(materials), "status": act_status, "deficit": deficit_count}],
            "AOOK": [{"count": len(materials), "status": act_status}],
            "KS2": [{"positions": len(materials), "status": act_status}],
            "KS3": [{"positions": len(materials), "status": act_status}],
        },
        "schedules": {
            "GPR": gpr,
            "SUPPLY": supply,
            "FINANCE": [{"deficit_positions": len(supply), "status": act_status}],
        },
    }
