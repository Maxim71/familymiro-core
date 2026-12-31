import html
import json
import re
from pathlib import Path

from django.http import JsonResponse

PIN_PATH = Path("storage_control/data/pinned_addons.json")

DETACHED_RULES = [
    (
        re.compile(r"(лестничн\S*\s+клетк|^\s*лк-\d+)", re.I),
        "Зона / помещение плана (не складская позиция)",
        "Число рядом с шифром ЛК относится к площади или отметке лестничной клетки, а не к штучному товару.",
        "Проверить ведомость помещений и отнести отделку/освещение/прокладку кабеля к зоне ЛК; со склада исключить.",
    ),
    (
        re.compile(r"тип\s+траншеи.*см\.\s*лист", re.I),
        "Ссылка на лист типовых разрезов (не товар)",
        "Число выдернуто из номера листа («см. лист 7»), а не из длины или количества материалов.",
        "Открыть лист 7 альбома ЭС: взять ширину, глубину, толщину песчаной постели, число труб и сигнальную ленту.",
    ),
    (
        re.compile(r"\b(дгу|ктп)\b", re.I),
        "Силовое оборудование (мощность / напряжение в скобках)",
        "В количество попала электрическая характеристика (200 кВт или 6/0,4 кВ), а не число агрегатов.",
        "Принимать и заказывать как 1 комплектную единицу по опросному листу; отдельно сверить массу, строповку, топливный бак и АВР.",
    ),
    (
        re.compile(r"\bввод\s*\d+", re.I),
        "Распределительный щит (номер ввода вместо объёма)",
        "Цифра из обозначения «Ввод 3» превратилась в кубометры (м3) при разборе спецификации.",
        "Сверить однолинейную схему ВРУ: номинал вводного автомата, число вводов, селективность и комплект наконечников.",
    ),
]


def build_pin_addon(raw_line: str, qty: float = 0.0, unit: str = "") -> dict | None:
    text = re.sub(r"\s+", " ", str(raw_line or "")).strip()
    if not text:
        return None
    for rx, domain, why_detached, engineering_note in DETACHED_RULES:
        if rx.search(text):
            return {
                "raw": text,
                "parsed_qty": f"{qty:g} {unit}".strip(),
                "fraction": "A: сноска/атрибут | B: инженерное дополнение",
                "domain": domain,
                "why_detached": why_detached,
                "engineering_note": engineering_note,
                "target_stage": (
                    "АР / Отделка и ранняя стадия (перенос из ЭС)"
                    if "Зона" in domain
                    else ("Смежный лист РД / ПТО" if "лист" in domain else "Оборудование / Спецпоставка")
                ),
                "synonyms": (
                    ["отделка ЛК", "лестничная клетка м2", "штукатурка и окраска ЛК", "освещение ЛК"]
                    if "Зона" in domain
                    else (
                        ["разрез траншеи ЭС", "песчаная постель кабеля", "сигнальная лента ЛСЭ", "труба ПНД двустенная"]
                        if "лист" in domain
                        else [text[:48], "комплектная поставка по опросному листу", "аналог по мощности/току"]
                    )
                ),
                "card_mark": f"PIN-MARK | {domain.split('(')[0].strip()}",
            }
    return None


def render_pin_card_html(addon: dict, cid: int) -> str:
    raw = html.escape(addon["raw"])
    pqty = html.escape(addon["parsed_qty"])
    dom = html.escape(addon["domain"])
    why = html.escape(addon["why_detached"])
    note = html.escape(addon["engineering_note"])
    return (
        "<div class='fm-pin-card' style='margin:8px 0;border:1px solid #0284c7;"
        "border-radius:10px;background:#071124;color:#e2e8f0;font-family:system-ui;font-size:12px;overflow:hidden;'>"
        "<div style='padding:7px 11px;background:#0c2240;border-bottom:1px solid #1e3a5f;"
        "display:flex;justify-content:space-between;gap:8px;align-items:center;flex-wrap:wrap;'>"
        f"<b style='color:#38bdf8;'>PIN A/B · {dom}</b>"
        f"<span style='color:#fbbf24;'>Сырое число: {pqty or '-'}</span></div>"
        "<div style='padding:9px 11px;display:grid;gap:5px;'>"
        f"<div><b>A (источник с листа):</b> {raw} — {why}</div>"
        f"<div style='color:#6ee7b7;'><b>B (инженерное действие):</b> {note}</div>"
        f"<div><button type='button' data-cid='{cid}' data-raw='{raw}' "
        "onclick=\"fetch('/api/pin-addon/',{method:'POST',"
        "headers:{'Content-Type':'application/x-www-form-urlencoded'},"
        "body:'client_id='+this.dataset.cid+'&raw='+encodeURIComponent(this.dataset.raw)})"
        ".then(function(){this.textContent='Закреплено в PIN';}.bind(this))\" "
        "style='padding:4px 9px;border:none;border-radius:6px;background:#0f766e;"
        "color:#fff;font-size:11px;font-weight:700;cursor:pointer;'>Закрепить pin</button></div>"
        "</div></div>"
    )


def handle_pin_addon_post(request):
    from storage_control.services.fleet_standby_dispatcher import get_fleet_state

    raw_line = (request.POST.get("raw") or "").strip()
    cid_raw = (request.POST.get("client_id") or "").strip()
    cid = int(cid_raw) if cid_raw.isdigit() else int(get_fleet_state().get("active_id") or 0)
    addon = build_pin_addon(raw_line)
    if not addon:
        return JsonResponse({"ok": False, "reason": "not_detached"})

    data = json.loads(PIN_PATH.read_text(encoding="utf-8")) if PIN_PATH.is_file() else {}
    if not isinstance(data, dict):
        data = {}
    bucket = data.setdefault(str(cid), [])
    if not any(x.get("raw") == addon["raw"] for x in bucket):
        bucket.append(addon)
    PIN_PATH.parent.mkdir(parents=True, exist_ok=True)
    PIN_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return JsonResponse({"ok": True, "client_id": cid, "count": len(bucket)})
