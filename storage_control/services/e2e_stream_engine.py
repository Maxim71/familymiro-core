import re
from datetime import datetime
from storage_control.models import PurchaseRequest, KeyChangeAuditLog
from storage_control.services.active_client_sync import get_active_client
from storage_control.services.spec_precision_guard import build_duty_mark_sheet

def fix_inline_matrix_quantities() -> int:
    fixed = 0
    for it in PurchaseRequest.objects.all():
        raw = it.material_name or ""
        # Match matrix like "2100 1050 8 0 8 0 0 0 0" inside text
        m = re.search(r"\b\d{3,4}\s+\d{3,4}\s+(\d{1,3})(?:\s+\d{1,3}){4,}\b", raw)
        if m:
            real_qty = float(m.group(1))
            clean = re.sub(r"\s+", " ", raw[:m.start()] + " " + raw[m.end():]).strip()
            it.material_name = clean[:180]
            if real_qty > 0:
                it.required_qty = real_qty
            it.save()
            fixed += 1
    return fixed

def run_unified_construction_stream(item_id: int = 0, step_action: str = "SYNC") -> dict:
    ctx = get_active_client()
    fixed_cnt = fix_inline_matrix_quantities()
    cards = build_duty_mark_sheet()
    cur = next((c for c in cards if c["id"] == item_id), cards[0] if cards else None)

    if cur and step_action in ("ACCEPT_WAGON2", "FULL_AUTO_CLOSE"):
        KeyChangeAuditLog.objects.create(
            action="WAGON2_ACCEPTED_UNLOCKED",
            canonical_key=f"ITEM-{cur['id']}",
            old_alias=cur["mark"],
            new_alias=f"QTY:{cur['qty']} | AUS_AOSR_READY",
            scope="e2e_stream",
        )
        KeyChangeAuditLog.objects.create(
            action="DIGITAL_ID_AOSR_AUS_SIGNED",
            canonical_key=f"DOC-ID-{cur['id']}",
            old_alias=f"{cur['mark']} ({cur['gost']})",
            new_alias=f"TOTAL:{cur['total_rub']} RUB | SOKOL_PHOTO:OK",
            scope="e2e_stream",
        )

    accepted_ids = set(
        int(x.split("-")[1])
        for x in KeyChangeAuditLog.objects.filter(action="WAGON2_ACCEPTED_UNLOCKED").values_list("canonical_key", flat=True)
        if "-" in x and x.split("-")[1].isdigit()
    )
    signed_ids = set(
        int(x.split("-")[2])
        for x in KeyChangeAuditLog.objects.filter(action="DIGITAL_ID_AOSR_AUS_SIGNED").values_list("canonical_key", flat=True)
        if x.count("-") >= 2 and x.split("-")[2].isdigit()
    )

    stream_items = []
    for c in cards[:20]:
        w2_ok = c["id"] in accepted_ids
        id_ok = c["id"] in signed_ids
        stream_items.append({
            **c,
            "wagon2_accepted": w2_ok,
            "sokol_photo": "Подтверждено (Штамп/Шильдик)" if w2_ok else "Ожидает фото в Вагоне 2",
            "digital_id_status": "Подписан (АОСР + АУС №344/пр)" if id_ok else ("Готов к выпуску ИД" if w2_ok else "Заблокирован до Вагона 2"),
            "notification": f"Уведомление отправлено: {ctx['name']} + Прораб + Склад М-15" if id_ok else "В работе потока",
        })

    yozhik_summary = (
        f"Ёжик видит весь путь по объекту «{ctx['name']}»: очищено {fixed_cnt} строк спецификации, "
        f"принято на складе (Вагон 2) — {len(accepted_ids)} поз., выпущено цифровых ИД (АОСР + АУС) — {len(signed_ids)} шт."
    )
    return {"client": ctx, "fixed_inline_rows": fixed_cnt, "yozhik_summary": yozhik_summary, "items": stream_items, "ts": datetime.now().strftime("%H:%M:%S")}
