import html
import re
from datetime import datetime
from urllib.parse import quote
from django.shortcuts import render
from storage_control.models import (
    KeyChangeAuditLog,
    PortalComposerProfile,
    PurchaseRequest,
)
from storage_control.services.active_client_sync import get_active_client
from storage_control.site_issue_resolver import (
    _is_stamp_line,
    _strip_prefix,
    extract_object_passport,
)

AOSR_PATHS = ("/export/aosr/", "/wagon/9/aosr/")

STAMP_NOISE_RE = re.compile(
    r"(кол\.уч|согласовано|проверил|н\.контр|разраб\.|tebnodi|взам\.\s*инв|"
    r"подп\.\s*дата|общество с ограниченной|расположенного по адресу|"
    r"изм\.\s*№?\s*док|изм\.\s*лист|изм\.\s*внес|\d{2}\.\d{2}\.\d{4}\s+б/н|"
    r"главный инженер|генеральный директор|лист листов|разрешение обозначение|"
    r"составил|платонов|малякина|владиславлева|^\d{2}:\d{2}:\d{6,7}:\d+|"
    r"^\d{2}\.\d{4}\s*-\s*[рp]\s*-\s*[а-яa-z0-9.]+)",
    re.I,
)
PAINT_RE = re.compile(
    r"(краск|покрас|окрас|эмал|водоэмульс|акрил|латекс|грунт|"
    r"ral\s*\d{3,4}|tikkurila|dulux|ceresit|caparol)",
    re.I,
)

def _build_paint_calc_and_svg(cid: int, rows: list[tuple[str, float, str]], note: str) -> tuple[str, str]:
    area_m2 = 0.0
    m_area = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:м2|м²|кв\.?\s*м)", note or "", re.I)
    if m_area:
        area_m2 = float(m_area.group(1).replace(",", "."))
    if area_m2 <= 0:
        for nm, qty, un in rows:
            if "м2" in un.lower() or "м²" in un.lower():
                area_m2 += qty
    if area_m2 <= 0 and rows:
        area_m2 = round(len(rows) * 18.0, 1)

    liters_2coats = round(area_m2 * 0.24, 1) if area_m2 > 0 else 0.0
    cans_10l = int((liters_2coats + 9.99) // 10) if liters_2coats > 0 else 0
    primer_l = round(area_m2 * 0.12, 1) if area_m2 > 0 else 0.0

    summary = (
        f"Расчёт по комментарию («{html.escape(note[:90] or 'отделка и покраска')}»): "
        f"площадь <b>{area_m2:g} м²</b> · краска (2 слоя, ~0.24 л/м²) = <b>{liters_2coats:g} л</b> "
        f"(<b>{cans_10l} бан. по 10 л</b>) · грунт глубокого проникновения = <b>{primer_l:g} л</b>."
        if area_m2 > 0
        else "На листе нет строк с краской и площадью — приложите лист ведомости отделки АР."
    )

    shown = (rows or [("Покраска (нет строк)", 0.0, "л")])[:5]
    h = 38 + len(shown) * 26
    bars = []
    for idx, (nm, qty, un) in enumerate(shown):
        y = 30 + idx * 26
        w = max(80, 320 - idx * 40)
        bars.append(
            f"<rect x='14' y='{y}' width='{w}' height='19' rx='4' fill='#0f766e33' stroke='#0f766e' stroke-width='1.4'/>"
            f"<text x='22' y='{y + 13}' font-size='10' fill='#0f172a'>{html.escape(nm[:46])} ({qty:g} {html.escape(un)})</text>"
        )
    svg = (
        f"<svg viewBox='0 0 460 {h}' width='100%' height='{h}' "
        "style='background:#f8fafc;border:1px solid #cbd5e1;border-radius:8px;margin:10px 0;font-family:system-ui;'>"
        f"<text x='14' y='18' font-size='10' font-weight='700' fill='#0f766e'>"
        f"Черепаха · Схема объекта #{cid} ({area_m2:g} м² / {liters_2coats:g} л краски)</text>"
        + "".join(bars)
        + "</svg>"
    )
    return summary, svg


def _render_pro_pto_doc(request, cid: int, passport: dict, doc_kind: str):
    from django.http import HttpResponse
    prof = PortalComposerProfile.objects.filter(id=cid).first()
    raw_obj = prof.customer_name if prof else f"Объект #{cid}"
    obj_name = re.sub(r"\s*[—-]\s*КЖ\s*\([^)]*\)", "", raw_obj).strip() or raw_obj
    today = datetime.now().strftime("%d.%m.%Y")

    rows = []
    if cid > 0:
        for r in PurchaseRequest.objects.filter(material_name__startswith=f"[#{cid} ").order_by("id")[:120]:
            clean = _strip_prefix(r.material_name)
            if not clean or clean.startswith("[+ЛОГИКА] "):
                continue
            if clean.startswith("[ЛИСТ] "):
                clean = clean[7:].strip()
            if _is_stamp_line(clean) or STAMP_NOISE_RE.search(clean):
                continue
            rows.append((clean, float(r.required_qty or 0.0), r.unit or "шт."))

    titles = {
        "aosr": ("АКТ ОСВИДЕТЕЛЬСТВОВАНИЯ СКРЫТЫХ РАБОТ (АОСР)", "Приказ Минстроя РФ от 16.05.2023 № 344/пр"),
        "ojr": ("ОБЩИЙ ЖУРНАЛ РАБОТ (ОЖР · РАЗДЕЛ 3)", "Приказ Минстроя РФ от 02.12.2022 № 1026/пр"),
        "jvk": ("ЖУРНАЛ ВХОДНОГО КОНТРОЛЯ КАЧЕСТВА (ЖВК)", "СП 48.13330.2019 · ГОСТ 24297"),
    }
    main_title, norm_ref = titles.get(doc_kind, titles["aosr"])
    line = "________________________________________"

    if doc_kind == "ojr":
        head_cols = "<th>№</th><th>Дата</th><th>Наименование и место выполнения работ</th><th>Объём</th><th>Подпись / контроль</th>"
        trs = "".join(
            f"<tr><td class='c'>{i}</td><td class='c'>{today}</td><td>{html.escape(nm)}</td>"
            f"<td class='r'>{qty:g} {html.escape(un)}</td><td></td></tr>"
            for i, (nm, qty, un) in enumerate(rows, start=1)
        )
    elif doc_kind == "jvk":
        head_cols = "<th>№</th><th>Дата поступления</th><th>Материал / изделие</th><th>Кол-во</th><th>Документ о качестве</th><th>Заключение</th>"
        trs = "".join(
            f"<tr><td class='c'>{i}</td><td class='c'>{today}</td><td>{html.escape(nm)}</td>"
            f"<td class='r'>{qty:g} {html.escape(un)}</td><td></td><td>Допущено</td></tr>"
            for i, (nm, qty, un) in enumerate(rows, start=1)
        )
    else:
        head_cols = "<th>№</th><th>Предъявленные к освидетельствованию работы / конструкции</th><th>Ед. изм.</th><th>Объём</th><th>Соответствие РД</th>"
        trs = "".join(
            f"<tr><td class='c'>{i}</td><td>{html.escape(nm)}</td><td class='c'>{html.escape(un)}</td>"
            f"<td class='r'>{qty:g}</td><td class='c'>Соответствует</td></tr>"
            for i, (nm, qty, un) in enumerate(rows, start=1)
        )

    if not trs:
        trs = "<tr><td colspan='6' class='c' style='padding:14px;color:#475569;'>По активному объекту пока нет принятых позиций.</td></tr>"

    page = (
        "<!doctype html><html lang='ru'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        f"<title>{main_title} · Объект #{cid}</title>"
        "<style>"
        "body{font-family:'Times New Roman',Liberation Serif,serif;background:#eef2f6;color:#0f172a;margin:0;padding:20px;font-size:13px;}"
        ".bar{max-width:860px;margin:0 auto 12px;display:flex;gap:8px;flex-wrap:wrap;justify-content:space-between;font-family:system-ui,sans-serif;}"
        ".bar a,.bar button{padding:7px 11px;border-radius:6px;border:1px solid #94a3b8;background:#fff;color:#0f172a;text-decoration:none;font-size:12px;font-weight:600;cursor:pointer;}"
        ".sheet{max-width:860px;margin:0 auto;background:#fff;border:1px solid #334155;padding:28px 34px;box-sizing:border-box;}"
        "h1{font-size:16px;text-align:center;margin:0 0 2px;}"
        ".sub{text-align:center;font-size:11px;color:#334155;margin-bottom:14px;}"
        ".meta div{margin:3px 0;border-bottom:1px dotted #94a3b8;padding-bottom:2px;}"
        "table{width:100%;border-collapse:collapse;margin:14px 0;font-size:12px;}"
        "th,td{border:1px solid #0f172a;padding:6px 8px;vertical-align:top;}"
        "th{background:#f1f5f9;text-align:center;}"
        ".c{text-align:center;}.r{text-align:right;white-space:nowrap;}"
        ".signs{display:grid;grid-template-columns:1fr 1fr;gap:18px 28px;margin-top:22px;font-size:12px;}"
        ".sig{border-bottom:1px solid #0f172a;height:24px;margin-bottom:3px;}"
        "@media print{body{background:#fff;padding:0;}.bar{display:none!important;}.sheet{border:none;padding:0;max-width:none;}}"
        "</style></head><body>"
        "<div class='bar'><div style='display:flex;gap:6px;flex-wrap:wrap;'>"
        f"<a href='?client_id={cid}&format=aosr'>АОСР (344/пр)</a>"
        f"<a href='?client_id={cid}&format=ojr'>ОЖР (1026/пр)</a>"
        f"<a href='?client_id={cid}&format=jvk'>ЖВК (входной контроль)</a>"
        f"<a href='/export/aosr/?client_id={cid}&format=individual'>Акт физлица</a></div>"
        "<button type='button' onclick='window.print()' style='background:#0f766e;color:#fff;border-color:#0f766e;'>Печать / PDF (A4)</button></div>"
        "<div class='sheet'>"
        f"<h1>{main_title}</h1><div class='sub'>{norm_ref} &middot; № {cid}-01 от {today}</div>"
        "<div class='meta'>"
        f"<div><b>Объект:</b> {html.escape(obj_name)}</div>"
        f"<div><b>Адрес / кадастровый №:</b> {html.escape(passport.get('address') or line)} / {html.escape(passport.get('cadastral') or '________________')}</div>"
        f"<div><b>Шифр РД:</b> {html.escape(passport.get('doc_code') or line)}</div>"
        f"<div><b>Заказчик:</b> {html.escape(passport.get('customer') or line)}</div>"
        f"<div><b>Проектировщик / СРО:</b> {html.escape(passport.get('designer') or line)} / {html.escape(passport.get('sro') or '________________')}</div>"
        "</div>"
        f"<table><thead><tr>{head_cols}</tr></thead><tbody>{trs}</tbody></table>"
        "<div class='signs'>"
        "<div><b>Застройщик (техзаказчик)</b><div class='sig'></div>подпись / ФИО</div>"
        "<div><b>Лицо, осуществляющее строительство</b><div class='sig'></div>подпись / ФИО</div>"
        "<div><b>Строительный контроль</b><div class='sig'></div>подпись / № НРС, ФИО</div>"
        "<div><b>Проектировщик (авторский надзор)</b><div class='sig'></div>подпись / ФИО</div>"
        "</div></div></body></html>"
    )
    res = HttpResponse(page)
    res["Cache-Control"] = "no-store"
    return res

class AosrPassportHeaderMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path.startswith("/manager-project/"):
            resp = self.get_response(request)
            ctype = resp.get("Content-Type", "")
            if resp.status_code == 200 and "text/html" in ctype and not getattr(resp, "streaming", False):
                from storage_control.services.fleet_standby_dispatcher import get_fleet_state
                from storage_control.services.floor_sanity_engine import evaluate_object_items
                q_cid = (request.GET.get("client_id") or "").strip()
                m_cid = int(q_cid) if q_cid.isdigit() else int(get_fleet_state().get("active_id") or 0)
                raw_list = []
                if m_cid > 0:
                    for r in PurchaseRequest.objects.filter(material_name__startswith=f"[#{m_cid} ").order_by("id")[:120]:
                        txt = _strip_prefix(r.material_name)
                        if not txt or txt.startswith("[+ЛОГИКА] "):
                            continue
                        if txt.startswith("[ЛИСТ] "):
                            txt = txt[7:].strip()
                        if _is_stamp_line(txt):
                            continue
                        raw_list.append({"name": txt, "unit": r.unit or "шт.", "qty": float(r.required_qty or 0.0)})
                ev = evaluate_object_items(raw_list)
                units_txt = " | ".join(f"{u}: {v:g}" for u, v in ev["totals_by_unit"].items()) or "0"
                src_txt = f"SHEET: {ev['sources']['SHEET']} · ENGINE: {ev['sources']['ENGINE']} · MISSING: {ev['sources']['MISSING']}"
                bar = (
                    "<div id='fm-engine-analytics' style='margin:10px 14px;padding:10px 14px;background:#0b1222;"
                    "border:1px solid #0f766e;border-radius:10px;color:#e2e8f0;font-family:system-ui;font-size:12px;'>"
                    f"<b style='color:#34d399;'>Аналитика движка (#{m_cid or '—'} · 1–{ev['floors']} эт.):</b> "
                    f"[{html.escape(units_txt)}] · [{src_txt}] · ПТО: {len(ev['pto_items'])} · "
                    f"Несоответствий норм: {len(ev.get('mismatches') or [])}</div>"
                ).encode("utf-8")
                m_body = re.search(rb"<body[^>]*>", resp.content, flags=re.I)
                if m_body:
                    idx = m_body.end()
                    resp.content = resp.content[:idx] + bar + resp.content[idx:]
                else:
                    resp.content = bar + resp.content
                if "Content-Length" in resp:
                    resp["Content-Length"] = str(len(resp.content))
                resp["Cache-Control"] = "no-store"
            return resp

        m_marka = re.match(r"^/marka/([^/]+)/aosr/?$", request.path)
        if m_marka:
            from urllib.parse import unquote
            slug_title = unquote(m_marka.group(1)).replace("-", " ").strip()
            doc_fmt = (request.GET.get("format") or request.GET.get("doc") or "aosr").strip().lower()
            if doc_fmt not in ("aosr", "ojr", "jvk"):
                doc_fmt = "aosr"
            cid_raw = (request.GET.get("client_id") or "").strip()
            cid = int(cid_raw) if cid_raw.isdigit() else int(get_active_client()["id"] or 0)
            resp = _render_pro_pto_doc(request, cid, extract_object_passport(cid), doc_fmt)
            if slug_title:
                body = resp.content.decode("utf-8", errors="ignore")
                body = body.replace(
                    "</h1>",
                    f" · {html.escape(slug_title[:60])}</h1>",
                    1,
                )
                resp.content = body.encode("utf-8")
                if "Content-Length" in resp:
                    resp["Content-Length"] = str(len(resp.content))
            return resp

        if not request.path.startswith(AOSR_PATHS):
            return self.get_response(request)

        cid_raw = (request.GET.get("client_id") or "").strip()
        cid = int(cid_raw) if cid_raw.isdigit() else int(get_active_client()["id"])
        p = extract_object_passport(cid)

        if request.GET.get("format") == "individual":
            prof = PortalComposerProfile.objects.filter(id=cid).first()
            note = (
                KeyChangeAuditLog.objects.filter(
                    scope="public_intake", canonical_key=f"CLIENT-{cid}"
                )
                .order_by("-id")
                .values_list("new_alias", flat=True)
                .first()
                or ""
            )
            paint_only = bool(PAINT_RE.search(note))
            rows = []
            qs = PurchaseRequest.objects.filter(
                material_name__startswith=f"[#{cid} "
            ).order_by("id")[:120]
            for r in qs:
                clean = _strip_prefix(r.material_name)
                if not clean or clean.startswith("[+ЛОГИКА] "):
                    continue
                if clean.startswith("[ЛИСТ] "):
                    clean = clean[7:].strip()
                if _is_stamp_line(clean) or STAMP_NOISE_RE.search(clean):
                    continue
                
                rows.append((clean, float(r.required_qty or 1.0), r.unit or "шт."))

            from storage_control.services.comment_report_layout import build_comment_report
            rep = build_comment_report(cid, note, rows)
            rows = rep['clean_rows']
            calc_summary, turtle_svg = rep['summary_html'], rep['svg']
            return render(
                request,
                "individual_act.html",
                {
                    "cid": cid,
                    "obj_name": re.sub(r"\s*[—-]\s*КЖ\s*\([^)]*\)", "", (prof.customer_name if prof else f"Объект #{cid}")).strip(),
                    "today": datetime.now().strftime("%d.%m.%Y"),
                    "customer": p.get("customer") or "______________________________",
                    "address": p.get("address") or "",
                    "rows": rows,
                    "calc_summary": calc_summary,
                    "turtle_svg": turtle_svg,
                },
            )

        response = self.get_response(request)
        if p.get("doc_code"):
            response["X-AOSR-Doc-Code"] = quote(p["doc_code"])
        if p.get("cadastral"):
            response["X-AOSR-Cadastral"] = quote(p["cadastral"])
        if p.get("sro"):
            response["X-AOSR-SRO"] = quote(p["sro"])

        ctype = response.get("Content-Type", "")
        is_html = "text/html" in ctype and not getattr(response, "streaming", False)
        if response.status_code == 200 and is_html and b"<body" in response.content:
            btn = (
                f'<a href="?client_id={cid}&format=individual" '
                'style="padding:6px 11px;border-radius:7px;background:#0f766e;'
                'color:#fff;text-decoration:none;font-size:11px;font-weight:700;">'
                "Акт для физлица (печать)</a>"
            )
            box = (
                '<div style="border:2px solid #0f172a;background:#f8fafc;'
                'color:#0f172a;padding:10px 14px;margin:12px;'
                'font-family:system-ui;font-size:12px;'
                'display:flex;justify-content:space-between;align-items:center;'
                'gap:10px;flex-wrap:wrap;">'
                f"<b>АОСР · Объект #{cid}</b>{btn}</div>"
            ).encode("utf-8")
            response.content = re.sub(
                rb"(<body[^>]*>)", rb"\1" + box, response.content, count=1
            )
            if "Content-Length" in response:
                response["Content-Length"] = str(len(response.content))
        return response
