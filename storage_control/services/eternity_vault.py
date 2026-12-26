from storage_control.models import KeyChangeAuditLog
from storage_control.services.public_intake_pipeline import _extract_lines_from_uploaded_file
from storage_control.services.zhuk_turtle_triton_bus import (
    _turtle_verify_between,
    _triton_compute_materials,
    _zhuk_parse_kzh,
)

def is_object_archived(client_id: int) -> bool:
    last = (
        KeyChangeAuditLog.objects.filter(
            scope=f"eternity_vault_{int(client_id)}",
            action__in=("VAULT_ARCHIVED", "VAULT_RESTORED"),
        )
        .order_by("-id")
        .first()
    )
    return bool(last and last.action == "VAULT_ARCHIVED")

def archive_object(client_id: int, reason: str = "Клиент ушёл на паузу") -> None:
    KeyChangeAuditLog.objects.create(
        action="VAULT_ARCHIVED",
        canonical_key=f"CLIENT-{int(client_id)}",
        old_alias="ACTIVE",
        new_alias=(reason or "Клиент ушёл на паузу")[:120],
        scope=f"eternity_vault_{int(client_id)}",
    )

def restore_and_reanalyze(client_id: int, client_name: str, uploaded_file=None, note: str = "") -> dict:
    cid = int(client_id)
    KeyChangeAuditLog.objects.create(
        action="VAULT_RESTORED",
        canonical_key=f"CLIENT-{cid}",
        old_alias="VAULT",
        new_alias=(uploaded_file.name if uploaded_file else "Возврат без нового файла")[:120],
        scope=f"eternity_vault_{cid}",
    )

    _, lines, meta = _extract_lines_from_uploaded_file(uploaded_file)
    blob = " ".join(lines + [note or "", client_name or ""]).lower()

    zhuk_preview = _zhuk_parse_kzh(lines, note)
    turtle = _turtle_verify_between(zhuk_preview, meta["scale"])

    gaps = []
    if not uploaded_file:
        gaps.append("Новый PDF/файл не приложен — проверены текущие данные объекта")
    if meta["scale_prob"] < 0.72:
        gaps.append(f"Масштаб ({meta['scale']}) не подтверждён явно в штампе")
    if not any(k in blob for k in ("h=", "высот", "потол")):
        gaps.append("Не найдена высота потолков / марша (H)")
    if not zhuk_preview["rebar_hits"] and zhuk_preview["is_kzh"]:
        gaps.append("Не указаны диаметры и длины арматуры")

    triton = _triton_compute_materials(zhuk_preview, turtle)
    zhuk_mode = "ACTIVE_FALLBACK" if (not lines or gaps) else "STANDBY_RESERVE"

    summary = (
        f"Черепаха: M {meta['scale']}, {turtle['concrete_m3']} м3 / {turtle['total_steel_kg']} кг ({turtle['verdict']}) | "
        f"Тритон: {triton['estimate_rub']} RUB | Жук: {zhuk_mode} | Пропусков Сокола: {len(gaps)}"
    )
    KeyChangeAuditLog.objects.create(
        action="VAULT_REANALYZED",
        canonical_key=f"CLIENT-{cid}",
        old_alias="; ".join(gaps)[:120] if gaps else "Пропусков нет",
        new_alias=summary[:120],
        scope=f"eternity_vault_{cid}",
    )
    return {"summary": summary, "gaps": gaps, "zhuk_mode": zhuk_mode}

def get_last_reanalysis(client_id: int) -> dict | None:
    lg = (
        KeyChangeAuditLog.objects.filter(
            scope=f"eternity_vault_{int(client_id)}",
            action="VAULT_REANALYZED",
        )
        .order_by("-id")
        .first()
    )
    if not lg:
        return None
    return {"summary": lg.new_alias, "gaps": lg.old_alias}
