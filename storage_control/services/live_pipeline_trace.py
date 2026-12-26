import time
from storage_control.site_issue_resolver import extract_object_passport

def build_client_pipeline_trace(
    pid: int,
    name: str,
    parsed_rows: list[dict],
    stamp_skipped: int,
    bus: dict,
) -> list[dict]:
    t0 = time.perf_counter()
    passport = extract_object_passport(pid)
    passport_fields = [k for k, v in passport.items() if v]
    gaps = []
    if not parsed_rows:
        gaps.append("нет строк спецификации")
    if not passport["doc_code"]:
        gaps.append("не найден шифр РД")
    if not passport["cadastral"]:
        gaps.append("не найден кадастр")
    sokol_ms = round((time.perf_counter() - t0) * 1000, 1)

    tu = bus["turtle"]
    zh = bus["zhuk"]
    tr = bus["triton"]
    branch = "КЖ / монолит и перемычки" if zh["is_kzh"] else "Общестрой / отделка"

    return [
        {
            "step": "1",
            "actor": "Запрос клиента",
            "role": "вход",
            "color": "#0284c7",
            "detail": f"Объект #{pid} · строк в базе: {len(parsed_rows)} · отсеяно штампа: {stamp_skipped}",
            "meta": "0.0 мс",
        },
        {
            "step": "2",
            "actor": "Сокол",
            "role": "дополняет",
            "color": "#0369a1",
            "detail": (
                f"Полей паспорта: {len(passport_fields)}"
                + (f" ({', '.join(passport_fields)})" if passport_fields else "")
                + (" · пропуски: " + ", ".join(gaps) if gaps else " · пропусков нет")
            ),
            "meta": f"{sokol_ms} мс",
        },
        {
            "step": "3",
            "actor": "Черепаха",
            "role": "подставляет",
            "color": "#059669",
            "detail": (
                f"Подставлен масштаб M {tu['scale']}, бетон {zh['concrete_grade']} "
                f"{tu['concrete_m3']} м³, сталь {tu['total_steel_kg']} кг ({tu['kg_per_m3']} кг/м³)"
            ),
            "meta": tu["verdict"],
        },
        {
            "step": "4",
            "actor": "Ёжик",
            "role": "ориентируется",
            "color": "#d97706",
            "detail": f"Ветка: {branch} · этапов: {len(bus['yozhik_stages'])} · первый: {bus['yozhik_stages'][0]}",
            "meta": "маршрут выбран",
        },
        {
            "step": "5",
            "actor": "Тритон",
            "role": "считает",
            "color": "#7c3aed",
            "detail": (
                f"Заказ: бетон {tr['concrete_order_m3']} м³ (+3%), арматура "
                f"{tr['rebar_order_kg']} кг (+5%), опалубка {tr['formwork_m2']} м²"
            ),
            "meta": f"{tr['estimate_rub']:,} ₽".replace(",", " "),
        },
    ]

def render_pipeline_trace_html(steps: list[dict]) -> str:
    cards = "".join(
        f"<div style='background:#fff;border:1px solid #cbd5e1;border-top:3px solid {s['color']};"
        f"border-radius:10px;padding:10px;font-size:12px;'>"
        f"<div style='display:flex;justify-content:space-between;gap:6px;align-items:center;'>"
        f"<b style='color:{s['color']};'>{s['step']}. {s['actor']}</b>"
        f"<span style='font-size:10px;color:#475569;background:#f1f5f9;padding:2px 6px;border-radius:999px;'>{s['role']}</span></div>"
        f"<div style='color:#0f172a;margin:5px 0;line-height:1.4;'>{s['detail']}</div>"
        f"<div style='font-size:10px;color:#64748b;font-family:monospace;'>{s['meta']}</div></div>"
        for s in steps
    )
    return (
        "<div style='margin-bottom:16px;'>"
        "<div style='font-size:11px;font-weight:800;color:#334155;margin-bottom:6px;letter-spacing:0.3px;'>"
        "ЖИВОЙ ПРОХОД ЗАПРОСА ПО ДВИГАТЕЛЮ (СОКОЛ ДОПОЛНЯЕТ &rarr; ЧЕРЕПАХА ПОДСТАВЛЯЕТ &rarr; ЁЖИК ОРИЕНТИРУЕТСЯ)"
        "</div>"
        f"<div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(185px,1fr));gap:8px;'>{cards}</div>"
        "</div>"
    )
