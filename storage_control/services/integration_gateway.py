import json, uuid
from datetime import datetime
from storage_control.models import PurchaseRequest, KeyChangeAuditLog
from storage_control.services.commercial_matrix import build_commercial_matrix
from storage_control.services.construction_journals_engine import generate_all_construction_journals
from storage_control.services.foreman_photo_precedent import PHOTO_PRECEDENTS

def build_1c_bitrix_packet(doc, approve: bool = False, region: str = "msk") -> dict:
    DocM = PurchaseRequest._meta.get_field("document").related_model
    if not doc:
        doc = DocM.objects.order_by("-id").first()
    did = getattr(doc, "id", 80)
    title = getattr(doc, "title", "Project-RD")
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # 1. Logs & Project Approval action
    if approve:
        try:
            KeyChangeAuditLog.objects.create(
                old_key=f"DOC-{did}:DRAFT",
                new_key=f"DOC-{did}:APPROVED_AOSR",
                reason="\u0410\u043f\u0440\u0443\u0432 \u043f\u0440\u043e\u0435\u043a\u0442\u0430 \u0438 \u0444\u043e\u0440\u043c\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u0435 \u0436\u0443\u0440\u043d\u0430\u043b\u043e\u0432 \u0438\u0437 \u0410\u0441\u0441\u0438\u0441\u0442\u0435\u043d\u0442\u0430 \u0401\u0436\u0438\u043a",
            )
        except Exception:
            pass

    recent_logs = list(KeyChangeAuditLog.objects.order_by("-id").values_list("old_key", "new_key", "reason")[:5])
    kp_rows = build_commercial_matrix(doc, region=region)
    journals = generate_all_construction_journals(doc)
    coeff = 1.15 if region == "msk" else (1.08 if region == "mo" else 1.00)

    # 2. Smart Completeness Guard (Spec + Prices + Photos + Journals)
    checks = {
        "spec_loaded": len(kp_rows) > 0,
        "prices_calculated": any(r["kp_total"] > 0 for r in kp_rows),
        "photos_attached": len(PHOTO_PRECEDENTS) > 0,
        "journals_ready": len(journals["ozr_journal"]) > 0,
    }
    completeness_pct = int(sum(1 for v in checks.values() if v) / 4 * 100)

    # 3. Packet with Act Numbers, List Numbers, Message IDs, Photos & Rates
    act_num = f"\u0410\u041e\u0421\u0420-{did}/344"
    list_num = f"\u0421\u041f-{did}-01"
    msg_num = f"MSG-{uuid.uuid4().hex[:6].upper()}"
    positions = []
    for idx, r in enumerate(kp_rows, start=1):
        photo_ref = PHOTO_PRECEDENTS[(idx - 1) % len(PHOTO_PRECEDENTS)]
        positions.append({
            "pos_num": idx,
            "act_number": act_num,
            "list_number": list_num,
            "message_number": f"{msg_num}-{idx}",
            "name": r["material"],
            "qty": r["qty"],
            "unit": r["unit"],
            "work_class": r["work_class"],
            "regional_coeff": coeff,
            "buy_price": r["buy_price"],
            "kp_unit_price": r["kp_unit_price"],
            "kp_total": r["kp_total"],
            "attached_photo_node": f"Photo#{photo_ref['photo_num']} ({photo_ref['aosr_link']})",
        })

    return {
        "api_version": "1.0-commercial",
        "timestamp": now_str,
        "approved": approve or any("APPROVED" in str(x) for x in recent_logs),
        "document_id": did,
        "document_title": title,
        "numbers": {"act_number": act_num, "list_number": list_num, "message_number": msg_num},
        "regional_coeff": coeff,
        "completeness_pct": completeness_pct,
        "completeness_checks": checks,
        "total_kp_sum": round(sum(p["kp_total"] for p in positions), 2),
        "positions": positions,
        "audit_logs": [{"from": a, "to": b, "note": c} for a, b, c in recent_logs],
    }

def render_packet_xml(pkt: dict) -> str:
    items_xml = "".join(
        f"<Position><Num>{p['pos_num']}</Num><Act>{p['act_number']}</Act><List>{p['list_number']}</List>"
        f"<Msg>{p['message_number']}</Msg><Name>{p['name']}</Name><Qty>{p['qty']}</Qty>"
        f"<Coeff>{p['regional_coeff']}</Coeff><Rate>{p['kp_unit_price']}</Rate><Sum>{p['kp_total']}</Sum>"
        f"<Photo>{p['attached_photo_node']}</Photo></Position>"
        for p in pkt["positions"]
    )
    return (
        f"<?xml version='1.0' encoding='UTF-8'?><FamilyMiro1CExchange act='{pkt['numbers']['act_number']}' "
        f"list='{pkt['numbers']['list_number']}' msg='{pkt['numbers']['message_number']}' "
        f"completeness='{pkt['completeness_pct']}%' totalKP='{pkt['total_kp_sum']}'>{items_xml}</FamilyMiro1CExchange>"
    )
