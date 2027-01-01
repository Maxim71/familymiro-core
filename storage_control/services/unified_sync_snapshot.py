import re
from pathlib import Path

from django.http import JsonResponse


def build_unified_snapshot(client_id: int | None = None) -> dict:
    from storage_control.models import PurchaseRequest
    from storage_control.services.fleet_standby_dispatcher import get_fleet_state
    from storage_control.services.pin_card_addon import build_pin_addon
    from storage_control.services.smart_route_learner import classify_spec_line

    cid = int(client_id or get_fleet_state().get("active_id") or 0)
    qs = (
        PurchaseRequest.objects.filter(material_name__startswith=f"[#{cid} ").order_by("id")
        if cid > 0
        else PurchaseRequest.objects.all().order_by("id")
    )

    seen = set()
    kp_rows = []
    ks2_ks3_rows = []
    journal_rows = []
    pin_rows = []

    for r in qs:
        raw_full = re.sub(r"\s+", " ", str(r.material_name or "")).strip()
        if not raw_full or "[+ЛОГИКА]" in raw_full:
            continue
        clean = re.sub(r"^\[#[^\]]+\]\s*", "", raw_full).strip()
        dedup_key = clean.lower()
        if not clean or dedup_key in seen:
            continue
        seen.add(dedup_key)

        qty = round(float(r.required_qty or 0.0), 3)
        unit = str(r.unit or "шт.").strip()
        from storage_control.services.assistant_signal_sync import LeanLean

        verdict = LeanLean(clean, qty, unit)
        if verdict.get("kind") == "pin_ab":
            addon = verdict["pin"]
            pin_rows.append({"name": clean, "qty": qty, "unit": unit, "domain": addon["domain"]})
            journal_rows.append({"journal": "ПТО / Сноски", "name": clean, "qty": qty, "unit": unit})
            continue

        item = {
            "name": clean,
            "qty": qty,
            "unit": unit,
            "bucket": verdict.get("bucket", "companion_mat"),
            "partner_pool": verdict.get("partner_pool", ""),
        }
        kp_rows.append(item)
        if item["bucket"] in ("work_smr", "work_and_companion"):
            ks2_ks3_rows.append(item)
        journal_rows.append({
            "journal": "ОЖР / АОСР (344/пр)" if item["bucket"] in ("work_smr", "work_and_companion") else "ЖВК (входной контроль)",
            "name": clean,
            "qty": qty,
            "unit": unit,
        })

    return {
        "ok": True,
        "client_id": cid,
        "counts": {
            "kp": len(kp_rows),
            "ks2_ks3": len(ks2_ks3_rows),
            "journals": len(journal_rows),
            "pin_ab": len(pin_rows),
        },
        "kp_rows": kp_rows,
        "ks2_ks3_rows": ks2_ks3_rows,
        "journal_rows": journal_rows,
        "pin_rows": pin_rows,
    }


def handle_unified_sync_api(request):
    raw_cid = (request.GET.get("client_id") or "").strip()
    cid = int(raw_cid) if raw_cid.isdigit() else None
    return JsonResponse(build_unified_snapshot(cid))


def handle_unified_kp_csv(request):
    from django.http import HttpResponse

    raw_cid = (request.GET.get("client_id") or "").strip()
    cid = int(raw_cid) if raw_cid.isdigit() else None
    snap = build_unified_snapshot(cid)

    def _ru_num(val: float) -> str:
        s = f"{float(val):.2f}".rstrip("0").rstrip(".")
        return s.replace(".", ",")

    lines = ["Позиция;Кол-во;Ед.;Контур;Пул партнёров"]
    for row in snap["kp_rows"]:
        nm = str(row["name"]).replace(";", ",").replace("\n", " ").strip()
        lines.append(f"{nm};{_ru_num(row['qty'])};{row['unit']};{row['bucket']};{row['partner_pool']}")

    payload = ("\ufeff" + "\r\n".join(lines) + "\r\n").encode("utf-8")
    resp = HttpResponse(payload, content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = 'attachment; filename="Conjuncture_KP_Matrix_clean.csv"'
    resp["Cache-Control"] = "no-store"
    return resp
