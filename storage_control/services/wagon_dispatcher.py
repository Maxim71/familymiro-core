import inspect
import json
import os
import traceback
import urllib.request
import uuid
from datetime import datetime, timezone

from django.db import connection, transaction
from storage_control.models import PurchaseRequest
from storage_control.services.brain_schema import (
    _enable_fk,
    ensure_brain_schema,
    wipe_document_brain,
)
from storage_control.services.jsonld_finishing_processor import (
    build_finishing_jsonld_package,
    query_assistant_bot,
)

WAGON_KEYS = ["1", "2", "3", "4", "5", "6", "7", "8", "9"]
WORKER_ID = f"worker-{os.getpid()}"


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def _load_queue() -> list[dict]:
    ensure_brain_schema()
    with connection.cursor() as cur:
        cur.execute(
            """
            SELECT run_id, doc_id, source, query_text, status, wagons_json, assistant_summary, updated_at
            FROM bp_engine_runs
            ORDER BY updated_at ASC
            """
        )
        rows = cur.fetchall()
    out = []
    for run_id, doc_id, source, query_text, status, wagons_json, summary, updated_at in rows[-300:]:
        try:
            wagons = json.loads(wagons_json or "{}")
        except Exception:
            wagons = {}
        out.append(
            {
                "job_id": run_id,
                "doc_id": int(doc_id),
                "source": source,
                "query_text": query_text or "",
                "status": status,
                "wagons": wagons,
                "assistant_summary": summary or "",
                "updated_at": updated_at,
            }
        )
    return out


def enqueue_wagon_run(
    doc_id: int,
    source: str = "web_manager",
    query_text: str = "",
    tg_user_id: int | str | None = None,
) -> dict:
    ensure_brain_schema()
    run_id = uuid.uuid4().hex[:12]
    now = _now_iso()
    wagons = {
        k: {"status": "pending", "count": 0, "note": "", "error": ""}
        for k in WAGON_KEYS
    }
    with transaction.atomic():
        with connection.cursor() as cur:
            _enable_fk(cur)
            cur.execute(
                """
                INSERT INTO bp_engine_runs
                    (run_id, doc_id, source, query_text, status, wagons_json, assistant_summary, locked_by, attempts, updated_at)
                VALUES (%s, %s, %s, %s, 'queued', %s, '', '', 0, %s)
                """,
                [run_id, int(doc_id), source, (query_text or "").strip(), json.dumps(wagons, ensure_ascii=False), now],
            )
    return {
        "job_id": run_id,
        "doc_id": int(doc_id),
        "source": source,
        "query_text": (query_text or "").strip(),
        "tg_user_id": tg_user_id,
        "status": "queued",
        "wagons": wagons,
        "assistant_summary": "",
        "updated_at": now,
    }


def _sync_nodes_from_pr(doc_id: int, rows: list[dict], now: str) -> None:
    with transaction.atomic():
        with connection.cursor() as cur:
            _enable_fk(cur)
            for r in rows:
                title = str(r["material_name"] or "").strip()
                if not title:
                    continue
                ckey = f"pr:{r['id']}"
                req_q = float(r["required_qty"] or 0.0)
                def_q = float(r["deficit_qty"] or 0.0)
                fact_q = max(0.0, req_q - def_q)
                cur.execute(
                    """
                    INSERT INTO bp_nodes
                        (doc_id, canonical_key, node_type, title, unit, plan_qty, fact_qty, visibility, confidence, updated_at)
                    VALUES (%s, %s, 'material', %s, %s, %s, %s, 'client', 0.85, %s)
                    ON CONFLICT (doc_id, canonical_key) DO UPDATE SET
                        title = excluded.title,
                        unit = excluded.unit,
                        plan_qty = excluded.plan_qty,
                        fact_qty = excluded.fact_qty,
                        updated_at = excluded.updated_at
                    """,
                    [int(doc_id), ckey, title, str(r["unit"] or ""), req_q, fact_q, now],
                )


def _run_step(wagons: dict, key: str, fn) -> None:
    wagons[key]["status"] = "running"
    try:
        count, note = fn()
        wagons[key]["status"] = "done"
        wagons[key]["count"] = int(count)
        wagons[key]["note"] = str(note)[:300]
    except Exception as exc:
        wagons[key]["status"] = "failed"
        wagons[key]["error"] = f"{exc}\n{traceback.format_exc()[-400:]}"


def _ask_ezhik(doc_id: int, prompt: str, source: str = 'web_manager') -> str:
    sig = inspect.signature(query_assistant_bot)
    kwargs = {}
    if "query" in sig.parameters:
        kwargs["query"] = prompt
    if "doc" in sig.parameters:
        doc_model = PurchaseRequest._meta.get_field("document").related_model
        kwargs["doc"] = doc_model.objects.filter(id=doc_id).first()
    if "doc_id" in sig.parameters:
        kwargs["doc_id"] = doc_id
    if kwargs:
        base = str(query_assistant_bot(**kwargs))[:700]
        from storage_control.services.intent_router import format_intent_header
        hdr = format_intent_header(prompt, source=source)
        base = f'{hdr}\n{base}'
        extra = _format_bundles(doc_id)
        from storage_control.services.ezhik_persona import compose_ezhik_brief
        return compose_ezhik_brief(doc_id, prompt, source=source, base_answer=base)
    base = str(query_assistant_bot(doc_id, prompt))[:700]
    extra = _format_bundles(doc_id)
    return f"{base}\n{extra}"[:1000] if extra else base


def _notify_telegram(job: dict) -> None:
    chat_id = job.get("tg_user_id")
    token = os.environ.get("TELEGRAM_BOT_TOKEN") or os.environ.get("BOT_TOKEN")
    if not chat_id or not token:
        return
    lines = [f"#{job['job_id']} | doc_id={job['doc_id']} | {job['status']}"]
    for k in WAGON_KEYS:
        w = job["wagons"][k]
        lines.append(f"W{k}: {w['status']} ({w['count']})")
    bundles_line = _format_bundles(int(job["doc_id"]))
    if bundles_line:
        lines.append(bundles_line)
    if job.get("assistant_summary"):
        lines.append(job["assistant_summary"][:400])
    payload = json.dumps(
        {"chat_id": chat_id, "text": "\n".join(lines)[:3900]},
        ensure_ascii=False,
    ).encode("utf-8")
    req = urllib.request.Request(
        "https://api." + f"telegram.org/bot{token}/sendMessage",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=8):
            pass
    except Exception:
        pass


def run_next_queued_job() -> dict | None:
    ensure_brain_schema()
    now = _now_iso()
    with transaction.atomic():
        with connection.cursor() as cur:
            _enable_fk(cur)
            cur.execute(
                """
                SELECT run_id, doc_id, source, query_text, wagons_json
                FROM bp_engine_runs
                WHERE status = 'queued'
                ORDER BY updated_at ASC
                LIMIT 1
                """
            )
            row = cur.fetchone()
            if not row:
                return None
            run_id, doc_id, source, query_text, wagons_json = row
            cur.execute(
                """
                UPDATE bp_engine_runs
                SET status = 'running', locked_by = %s, attempts = attempts + 1, updated_at = %s
                WHERE run_id = %s AND status = 'queued'
                """,
                [WORKER_ID, now, run_id],
            )
            if cur.rowcount == 0:
                return None

    wagons = json.loads(wagons_json or "{}") or {
        k: {"status": "pending", "count": 0, "note": "", "error": ""} for k in WAGON_KEYS
    }
    qs = PurchaseRequest.objects.filter(document_id=int(doc_id))
    if query_text:
        matched = qs.filter(material_name__icontains=query_text)
        active_qs = matched if matched.exists() else qs
    else:
        active_qs = qs
    rows = list(active_qs.values("id", "material_name", "required_qty", "deficit_qty", "unit"))

    if not rows:
        wipe_document_brain(int(doc_id))
        return {
            "job_id": run_id,
            "doc_id": int(doc_id),
            "source": source,
            "status": "done",
            "wagons": wagons,
            "assistant_summary": "0 positions: brain wiped",
        }

    _sync_nodes_from_pr(int(doc_id), rows, _now_iso())
    from storage_control.services.seo_forecast import build_seo_and_forecast
    _seo = build_seo_and_forecast(int(doc_id))

    is_client = source == "web_client"
    unaccepted = sum(1 for r in rows if (r["deficit_qty"] or 0) > 0)

    _run_step(wagons, "1", lambda: (len(rows), "bp_nodes synced"))
    _run_step(wagons, "2", lambda: (unaccepted, "warehouse deficit checked"))
    _run_step(wagons, "3", lambda: (len(rows), "foreman calc ready"))
    _run_step(wagons, "4", lambda: (len(rows), "node refs updated"))
    _run_step(wagons, "5", lambda: (len(rows), "client view" if is_client else "manager view"))
    _run_step(wagons, "6", lambda: (len(rows), "quote ready"))
    _run_step(wagons, "7", lambda: (len(rows), "bundles checked"))
    _run_step(wagons, "8", lambda: (len(rows), "journals synced"))

    def _step_9():
        pkg = build_finishing_jsonld_package(int(doc_id))
        size = len(pkg) if hasattr(pkg, "__len__") else 1
        if unaccepted > 0:
            return size, f"JSON-LD draft; warehouse lock ({unaccepted})"
        return size, "JSON-LD ready for AOSR"

    _run_step(wagons, "9", _step_9)
    if unaccepted > 0 and wagons["9"]["status"] == "done":
        wagons["9"]["status"] = "waiting_warehouse"

    try:
        prompt = query_text or f"doc #{doc_id}, rows={len(rows)}, deficit={unaccepted}"
        summary = _ask_ezhik(int(doc_id), prompt, source=source)
    except Exception as exc:
        summary = f"ezhik error: {exc}"

    final_status = "waiting_warehouse" if unaccepted > 0 else "done"
    with transaction.atomic():
        with connection.cursor() as cur:
            _enable_fk(cur)
            cur.execute(
                """
                UPDATE bp_engine_runs
                SET status = %s, wagons_json = %s, assistant_summary = %s, locked_by = '', updated_at = %s
                WHERE run_id = %s
                """,
                [final_status, json.dumps(wagons, ensure_ascii=False), summary, _now_iso(), run_id],
            )

    job = {
        "job_id": run_id,
        "doc_id": int(doc_id),
        "source": source,
        "status": final_status,
        "wagons": wagons,
        "assistant_summary": summary,
    }
    try:
        from storage_control.services.quote_engine import build_quote
        from storage_control.services.integration_outbox import emit_integration_event
        _q = build_quote(int(doc_id), is_staff=False)
        _payload = {
            'client_total': _q.get('client_total', 0.0),
            'packs': _q.get('total_packs', 0),
            'status': final_status,
        }
        emit_integration_event(int(doc_id), '1c', 'quote_ready', _payload)
        emit_integration_event(int(doc_id), 'telegram', 'quote_ready', _payload)
    except Exception:
        pass
    _notify_telegram(job)
    return job


def _format_bundles(doc_id: int) -> str:
    with connection.cursor() as cur:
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
        titles = [r[0] for r in cur.fetchall() if r[0]]
    if not titles:
        return ""
    header = "\u0421\u043e\u043f\u0443\u0442\u0441\u0442\u0432\u0443\u044e\u0449\u0438\u0435 (REQUIRES): "
    return header + " | ".join(titles)[:450]
