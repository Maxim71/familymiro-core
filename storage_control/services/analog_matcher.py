import re
import hashlib
import json
import math
from datetime import datetime, timezone

from django.db import connection, transaction
from storage_control.services.brain_schema import _enable_fk, ensure_brain_schema
from storage_control.services.integration_outbox import emit_integration_event
from storage_control.services.quote_engine import _pick_pack

def _now() -> str:
    return datetime.now(timezone.utc).isoformat()

def _classify_by_rules(text: str, rules: list[tuple[str, list[str]]]) -> str:
    low = (text or "").lower()
    for cat, tokens in rules:
        if any(re.search(r"(?<![0-9a-z\u0430-\u044f\u0451])" + re.escape(tok), low) for tok in tokens):
            return cat
    return "unknown"

def _alert_mismatch(doc_id: int, node_id: int, src_cat: str, alt_pattern: str, alt_cat: str) -> None:
    payload = {
        "severity": "critical",
        "code": "CROSS_CATEGORY_BLOCKED",
        "node_id": int(node_id),
        "source_category": src_cat,
        "candidate_pattern": alt_pattern,
        "candidate_category": alt_cat,
        "comment": MISMATCH_MSG,
    }
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True)
    idem = "alt_err:" + hashlib.sha256(f"{doc_id}|{raw}".encode("utf-8")).hexdigest()[:24]
    with transaction.atomic():
        with connection.cursor() as cur:
            _enable_fk(cur)
            cur.execute(
                """
                INSERT INTO bp_domain_events
                    (doc_id, idempotency_key, source, event_type, node_id, add_to_journal, add_to_schedule, payload_json, created_at)
                VALUES (%s, %s, 'worker', 'analog_category_mismatch', %s, 1, 0, %s, %s)
                ON CONFLICT (idempotency_key) DO NOTHING
                """,
                [int(doc_id), idem, int(node_id), raw, _now()],
            )
    emit_integration_event(int(doc_id), "telegram", "analog_category_mismatch", payload)
    emit_integration_event(int(doc_id), "1c", "analog_category_mismatch", payload)


def _detect_subtype(text: str) -> str:
    low = (text or "").lower()
    if "фальш-пол" in low or "фальшпол" in low:
        return "raised_floor"
    if "8509" in low or "угол" in low:
        return "angle"
    if "103-2006" in low or "полос" in low:
        return "strip"
    if "швелл" in low:
        return "channel"
    if "арматур" in low:
        return "rebar"
    if "пр-" in low:
        return "lintel"
    return "generic"


MANUAL_ONLY_SUBTYPES = {"raised_floor", "lintel", "channel", "rebar", "angle"}
MISMATCH_MSG = (
    "\u042d\u0442\u043e \u043d\u0435 \u0430\u043d\u0430\u043b\u043e\u0433 "
    "\u043f\u043e \u043d\u0430\u0437\u043d\u0430\u0447\u0435\u043d\u0438\u044e. "
    "\u0422\u0440\u0435\u0431\u0443\u0435\u0442\u0441\u044f "
    "\u0441\u043e\u0433\u043b\u0430\u0441\u043e\u0432\u0430\u043d\u0438\u0435"
)

def _extract_section_metrics(text: str) -> dict:
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*[x\u0445\u00d7]\s*(\d+(?:[.,]\d+)?)", str(text or "").lower())
    if not m:
        return {"section": "", "ix": 0.0, "area": 0.0}
    h = float(m.group(1).replace(",", "."))
    b = float(m.group(2).replace(",", "."))
    area = round(b * h, 2)
    ix = round((b * (h ** 3)) / 12.0, 2)
    return {"section": f"{h:g}x{b:g}", "ix": ix, "area": area}

def find_deficit_analogs(doc_id: int, is_staff: bool = False, node_id: int | None = None) -> dict:
    ensure_brain_schema()
    with connection.cursor() as cur:
        cur.execute(
            "SELECT category, match_tokens FROM bp_behavior_rules WHERE active = 1 ORDER BY priority ASC"
        )
        rules = [
            (str(cat).strip().lower(), [t.strip().lower() for t in (toks or "").split(",") if t.strip()])
            for cat, toks in cur.fetchall()
        ]
        params = [int(doc_id)]
        node_filter = ""
        if node_id:
            node_filter = " AND id = %s"
            params.append(int(node_id))
        cur.execute(
            f"""
            SELECT id, title, unit, plan_qty, fact_qty
            FROM bp_nodes
            WHERE doc_id = %s AND node_type = 'material' AND plan_qty > fact_qty{node_filter}
            ORDER BY (plan_qty - fact_qty) DESC, id ASC
            """,
            params,
        )
        deficits = cur.fetchall()
        cur.execute("SELECT item_group, cost_price, margin_pct FROM bp_supplier_prices")
        group_prices = {g: (float(c), float(m)) for g, c, m in cur.fetchall()}
        cur.execute(
            "SELECT pattern, priority, cost_price, margin_pct, supplier FROM bp_sku_prices ORDER BY priority ASC, pattern ASC"
        )
        sku_rows = [
            (str(pat).strip(), str(pat).strip().lower(), int(prio), float(cost), float(margin), str(sup or ""))
            for pat, prio, cost, margin, sup in cur.fetchall()
        ]

    results = []
    blocked_alerts = 0
    for nid, title, unit, plan_q, fact_q in deficits:
        deficit_qty = round(max(0.0, float(plan_q or 0.0) - float(fact_q or 0.0)), 3)
        src_cat = _classify_by_rules(title, rules)
        src_sub = _detect_subtype(title)
        src_sec = _extract_section_metrics(title)
        manual_only = src_cat in ('raised_floor', 'doors_fire', 'concrete') or src_sub in MANUAL_ONLY_SUBTYPES
        base_group, base_pack_size, base_pack_label = _pick_pack(title, unit)
        base_packs = int(math.ceil(deficit_qty / base_pack_size)) if deficit_qty > 0 else 0
        base_order_qty = round(base_packs * base_pack_size, 3)

        base_cost, base_margin = group_prices.get(base_group, (100.0, 20.0))
        matched_pat = ""
        tlow = (title or "").lower()
        for _, pat_low, _, sc, sm, _ in sku_rows:
            if pat_low and pat_low in tlow:
                base_cost, base_margin = sc, sm
                matched_pat = pat_low
                break

        base_client_unit = round(base_cost * (1.0 + base_margin / 100.0), 2)
        base_client_total = round(base_order_qty * base_client_unit, 2)
        base_cost_total = round(base_order_qty * base_cost, 2)

        alternatives = []
        rejection_note = ""
        if src_cat != "unknown" and not manual_only:
            for pat_raw, pat_low, prio, sc, sm, sup in sku_rows:
                if pat_low == matched_pat:
                    continue
                alt_cat = _classify_by_rules(pat_raw, rules)
                from storage_control.services.type_guard import is_pair_allowed
                _pair_ok, _src_t, _cand_t, _pair_msg = is_pair_allowed(title, pat_raw)
                alt_sub = _detect_subtype(pat_raw)
                if not _pair_ok or alt_cat != src_cat or alt_sub != src_sub:
                    rejection_note = MISMATCH_MSG
                    if alt_cat != "unknown":
                        _alert_mismatch(int(doc_id), int(nid), src_cat, pat_raw, alt_cat)
                        blocked_alerts += 1
                    continue
                alt_sec = _extract_section_metrics(pat_raw)
                if src_sec['ix'] > 0 and alt_sec['ix'] > 0 and alt_sec['ix'] < src_sec['ix']:
                    rejection_note = MISMATCH_MSG
                    continue
                _, alt_pack_size, alt_pack_label = _pick_pack(pat_raw, unit)
                alt_packs = int(math.ceil(deficit_qty / alt_pack_size)) if deficit_qty > 0 else 0
                alt_order_qty = round(alt_packs * alt_pack_size, 3)
                alt_client_unit = round(sc * (1.0 + sm / 100.0), 2)
                alt_client_total = round(alt_order_qty * alt_client_unit, 2)
                alt_cost_total = round(alt_order_qty * sc, 2)
                alt_item = {
                    "pattern": pat_raw,
                    "category": alt_cat,
                    "priority": prio,
                    "section": alt_sec["section"],
                    "ix": alt_sec["ix"],
                    "supplier": sup,
                    "pack_label": alt_pack_label,
                    "packs": alt_packs,
                    "packs_diff": alt_packs - base_packs,
                    "order_qty": alt_order_qty,
                    "client_unit_price": alt_client_unit,
                    "client_total": alt_client_total,
                    "price_diff": round(alt_client_total - base_client_total, 2),
                    "price_diff_pct": round(((alt_client_total - base_client_total) / base_client_total) * 100.0, 1)
                    if base_client_total > 0
                    else 0.0,
                }
                if is_staff:
                    alt_item["cost_unit_price"] = sc
                    alt_item["margin_delta"] = round(
                        (alt_client_total - alt_cost_total) - (base_client_total - base_cost_total),
                        2,
                    )
                alternatives.append(alt_item)

        alternatives.sort(key=lambda x: (abs(x['ix'] - src_sec['ix']), x['price_diff'], x['packs_diff'], x['priority']))
        results.append(
            {
                "node_id": int(nid),
                "title": title,
                "category": src_cat,
                "deficit_qty": deficit_qty,
                "base_pack_label": base_pack_label,
                "base_packs": base_packs,
                "base_order_qty": base_order_qty,
                "subtype": src_sub,
                "manual_approval_only": manual_only,
                "section": src_sec["section"],
                "ix": src_sec["ix"],
                "rejection_note": MISMATCH_MSG if manual_only else rejection_note,
                "base_client_unit": base_client_unit,
                "base_client_total": base_client_total,
                "alternatives": alternatives[:5],
            }
        )

    return {
        "ok": True,
        "doc_id": int(doc_id),
        "mode": "manager_with_margin" if is_staff else "client_clean",
        "deficit_positions": len(results),
        "blocked_cross_category": blocked_alerts,
        "items": results,
    }
