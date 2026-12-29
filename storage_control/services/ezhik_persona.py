from django.db import connection
from storage_control.services.intent_router import analyze_request

PROFILE_NAME = "ezhik_auditor_v2"

def compose_ezhik_brief(doc_id: int, prompt: str, source: str = "web_manager", base_answer: str = "") -> str:
    info = analyze_request(prompt, source=source)
    counts = {"material": 0, "bundle": 0, "seo_cluster": 0, "schedule_node": 0}
    deficit_nodes = 0
    journal_entries = 0
    bundles = []

    with connection.cursor() as cur:
        cur.execute(
            """
            SELECT node_type, COUNT(*), SUM(CASE WHEN plan_qty > fact_qty THEN 1 ELSE 0 END)
            FROM bp_nodes
            WHERE doc_id = %s
            GROUP BY node_type
            """,
            [int(doc_id)],
        )
        for ntype, cnt, def_cnt in cur.fetchall():
            if ntype in counts:
                counts[ntype] = int(cnt or 0)
            if ntype == "material":
                deficit_nodes = int(def_cnt or 0)

        cur.execute(
            "SELECT COUNT(*) FROM bp_domain_events WHERE doc_id = %s AND add_to_journal = 1",
            [int(doc_id)],
        )
        row = cur.fetchone()
        journal_entries = int(row[0] or 0) if row else 0

        cur.execute(
            """
            SELECT DISTINCT b.title
            FROM bp_synapses s
            JOIN bp_nodes b ON b.id = s.dst_node_id
            WHERE s.doc_id = %s AND s.relation = 'REQUIRES' AND b.node_type = 'bundle'
            ORDER BY b.title
            """,
            [int(doc_id)],
        )
        bundles = [r[0] for r in cur.fetchall() if r[0]]

    miss = ", ".join(info["missing"]) if info["missing"] else "-"
    lock_text = (
        f"\u0421\u0422\u041e\u041f-\u0417\u0410\u041c\u041e\u041a \u04122 ({deficit_nodes})"
        if deficit_nodes > 0
        else "\u041f\u0440\u0438\u0451\u043c\u043a\u0430 \u04122 \u0437\u0430\u043a\u0440\u044b\u0442\u0430"
    )
    lines = [
        f"[\u0401\u0436\u0438\u043a+1:{PROFILE_NAME} | role={info['role']} | intent={info['intent']} | missing={miss}]",
        (
            f"\u0424\u0430\u043a\u0442 doc #{doc_id}: "
            f"mat={counts['material']}, bundle={counts['bundle']}, "
            f"seo={counts['seo_cluster']}, journal={journal_entries}, "
            f"sched={counts['schedule_node']} | {lock_text}"
        ),
    ]
    if bundles:
        lines.append("REQUIRES: " + " | ".join(bundles)[:360])
    bus_line = _probe_sokol_and_triton(doc_id)
    if bus_line:
        lines.append(bus_line)
    if base_answer:
        lines.append(str(base_answer)[:280])
    return "\n".join(lines)[:1000]


def _probe_sokol_and_triton(doc_id: int) -> str:
    parts = []
    try:
        from storage_control.models import PurchaseRequest
        from storage_control.services.sokol_quality_sanitizer import audit_sokol_parser_quality
        doc_model = PurchaseRequest._meta.get_field("document").related_model
        doc = doc_model.objects.filter(id=int(doc_id)).first()
        res = audit_sokol_parser_quality(doc=doc)
        if isinstance(res, dict):
            score = res.get("score", res.get("quality", res.get("clean_ratio", "ok")))
            parts.append(f"Sokol={score}")
        else:
            parts.append("Sokol=ok")
    except Exception as exc:
        parts.append(f"Sokol=err:{type(exc).__name__}")

    try:
        from storage_control.services.zhuk_turtle_triton_bus import (
            _triton_compute_materials,
            _turtle_verify_between,
        )
        turtle = _turtle_verify_between({'concrete_grade': 'B25', 'concrete_m3_raw': 0, 'rebar_hits': []}, "1:100")
        triton = _triton_compute_materials({'concrete_grade': 'B25', 'concrete_m3_raw': 0, 'rebar_hits': []}, turtle if isinstance(turtle, dict) else {})
        parts.append(f"Triton={'ok' if isinstance(triton, dict) else 'raw'}")
    except Exception as exc:
        parts.append(f"Triton=err:{type(exc).__name__}")

    return " | ".join(parts)
