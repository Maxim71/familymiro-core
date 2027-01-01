from pathlib import Path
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
        "</div></div><script src='/static/fm_pl_nodes.js'></script></body></html>"
    )
    res = HttpResponse(page)
    res["Cache-Control"] = "no-store"
    return res

class AosrPassportHeaderMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path == "/api/construction-search/":
            from storage_control.services.construction_search import handle_construction_search
            return handle_construction_search(request)

        if request.path == "/api/assistant-signal/":
            from storage_control.services.assistant_signal_sync import handle_assistant_signal
            return handle_assistant_signal(request)

        if request.path.startswith("/assistant/"):
            from storage_control.services.assistant_signal_sync import inject_assistant_signal
            return inject_assistant_signal(request, self.get_response(request))

        if request.path == "/api/supplier-outbox-sink/" and request.method == "POST":
            from storage_control.services.manager_console_sync import handle_supplier_sink
            return handle_supplier_sink(request)

        if request.path.startswith("/manager-console/"):
            from storage_control.services.manager_console_sync import inject_manager_console_sync
            return inject_manager_console_sync(request, self.get_response(request))

        if request.path == "/api/unified-kp.csv" or "conjuncture" in request.path.lower():
            from storage_control.services.unified_sync_snapshot import handle_unified_kp_csv
            return handle_unified_kp_csv(request)

        if request.path == "/api/unified-sync/":
            from storage_control.services.unified_sync_snapshot import handle_unified_sync_api
            return handle_unified_sync_api(request)

        if request.path.startswith("/market-hub/seo/"):
            from storage_control.services.market_seo_live import render_live_market_seo
            return render_live_market_seo(request)

        if request.path == "/api/partner-teach-group/" and request.method == "POST":
            from storage_control.services.partner_pool_router import handle_teach_group_post
            return handle_teach_group_post(request)

        if request.path == "/api/merge-continuation/" and request.method == "POST":
            from storage_control.services.full_reset_service import handle_merge_continuation_request
            return handle_merge_continuation_request(request)

        if request.path.startswith("/chat-bot/") or request.path.startswith("/api/chat-bot/"):
            from storage_control.services.pro_chat_bot import handle_chat_bot
            return handle_chat_bot(request)

        if request.path == "/api/pin-addon/" and request.method == "POST":
            from storage_control.services.pin_card_addon import handle_pin_addon_post
            return handle_pin_addon_post(request)

        if request.path.startswith("/train-walk/"):
            from storage_control.services.train_daily_walk import render_train_walk_response
            return render_train_walk_response()

        if request.path == "/api/close-prorab-node/" and request.method == "POST":
            from storage_control.services.prorab_nodes_handler import handle_close_prorab_node
            return handle_close_prorab_node(request)

        if request.path == "/static/fm_blog_showcase.js":
            from django.http import HttpResponse
            jf = Path("storage_control/static/fm_blog_showcase.js")
            rj = HttpResponse(jf.read_bytes() if jf.is_file() else b"", content_type="application/javascript; charset=utf-8")
            rj["Cache-Control"] = "no-store"
            return rj

        if request.path in ("/sitemap.xml", "/blog/rss.xml"):
            from django.http import HttpResponse
            base = request.build_absolute_uri("/").rstrip("/")
            if request.path == "/sitemap.xml":
                urls = [f"{base}/blog/", f"{base}/new-client/"]
                xml = (
                    "<?xml version='1.0' encoding='UTF-8'?>"
                    "<urlset xmlns='http://sitemaps.org'>"
                    + "".join(f"<url><loc>{html.escape(u)}</loc></url>" for u in urls)
                    + "</urlset>"
                )
                return HttpResponse(xml, content_type="application/xml; charset=utf-8")
            rss = (
                "<?xml version='1.0' encoding='UTF-8'?>"
                "<rss version='2.0'><channel>"
                "<title>FM - Инженерные паспорта и разборы РД</title>"
                f"<link>{html.escape(base)}/blog/</link>"
                "<description>Кабельные паспорта, узлы и атрибуты спецификаций РД</description>"
                f"<item><title>Лента разборов FM</title><link>{html.escape(base)}/blog/</link></item>"
                "</channel></rss>"
            )
            return HttpResponse(rss, content_type="application/rss+xml; charset=utf-8")

        if request.path.startswith("/blog/"):
            import json as _json
            from django.http import HttpResponse
            from storage_control.services.floor_sanity_engine import TOLERANCE_RE

            active_tag = (request.GET.get("tag") or "").strip().lower()
            attr_rx = re.compile(
                r"(^\s*[lh]\s*=\s*[\d.,]*\.?\s*$|"
                r"^\s*[øØdD]\s*\d+[,\s]*l\s*=\s*$|"
                r"^\s*sn\d+[,\s]*\d+\s*[нНnN]|"
                r"\bl\s*=\s*$)",
                re.I,
            )

            posts = []
            all_tags = []
            prev_parent = "Общие данные раздела"

            for r in PurchaseRequest.objects.all().order_by("id")[:200]:
                raw_nm = _strip_prefix(r.material_name or "").strip()
                if not raw_nm:
                    continue
                qty = float(r.required_qty or 0.0)
                unit = r.unit or "шт."
                cable_rx = re.compile(r"(пвбшв|ввгнг|авбшв|аввг|ппгнг)", re.I)
                is_cable = bool(cable_rx.search(raw_nm))
                if is_cable:
                    clean_cable = re.sub(r"\s*\bL\s*=\s*$", "", raw_nm, flags=re.I).strip()
                    prev_parent = clean_cable
                    low_c = clean_cable.lower()
                    tags = ["силовой-кабель", "эс-0-4-кв", "инженерный-разбор"]
                    for tg in tags:
                        if tg not in all_tags:
                            all_tags.append(tg)
                    if active_tag and active_tag not in tags:
                        continue
                    is_armored = "пвбш" in low_c or "авбш" in low_c
                    km = qty / 1000.0
                    if "5x185" in low_c or "5х185" in low_c:
                        mass_txt = f"~{km * 9.0:.1f}-{km * 11.0:.1f} т (ориентир 9-11 т/км, барабаны № 20-22, длинномер + кран)"
                    elif "5x95" in low_c or "5х95" in low_c:
                        mass_txt = f"~{km * 5.0:.1f}-{km * 6.2:.1f} т (ориентир 5.0-6.2 т/км, полноразмерные барабаны, манипулятор)"
                    else:
                        mass_txt = f"~{km * 0.22:.2f}-{km * 0.28:.2f} т (ориентир 0.22-0.28 т/км, бухты или малые барабаны)"
                    passport = (
                        f"<b>Конструкция и область:</b> {'5 медных жил, СПЭ-изоляция, стальная броня, шланг нг(А)-LS до 1 кВ (грунт/каналы)' if is_armored else '5 медных жил, ПВХ-изоляция нг(А)-LS без брони (лотки, трубы, внутри зданий)'}. "
                        f"<b>Масса и доставка ({qty:g} м):</b> {mass_txt}; приёмка по паспорту завода и № барабана в ЖВК. "
                        f"<b>Монтаж:</b> {'песчаная постель / труба Ø110 SN10, сигнальная лента, контроль радиуса изгиба и АОСР (344/пр) до засыпки' if is_armored else 'прокладка в лотках/трубах без натяжения, маркировка трассы'}. "
                        f"<b>Муфты и зажим:</b> {'соединительные термоусаживаемые муфты СТп с заземлением брони, наконечники ТМЛ под гидроопрессовку или болтовые со срывными головками' if is_armored else 'наконечники НШВИ (для многопроволочных жил) или прямой зажим в клеммник автомата'}. "
                        "<b>Сопротивление (ПУЭ):</b> до включения — замер изоляции мегаомметром (не ниже 0.5 МОм для линий до 1 кВ), фазировка и петля фаза-ноль с протоколом ЭТЛ."
                    )
                    posts.append({
                        "title": f"{clean_cable} ({qty:g} {unit}) - инженерный паспорт кабеля",
                        "parent": clean_cable,
                        "attr": clean_cable,
                        "val": f"{qty:g} {unit}",
                        "tags": tags,
                        "body_html": passport,
                    })
                    continue
                if re.search(r"уплотнител\S*\s+кабел", raw_nm, re.I):
                    clean_seal = re.sub(r"\s*(?:или\s+)?[/,]?\s*\bl\s*=\s*$", "", raw_nm, flags=re.I).strip()
                    prev_parent = clean_seal
                    tags = ["трубы-и-трассы", "эс-0-4-кв", "спецификация-рд"]
                    for tg in tags:
                        if tg not in all_tags:
                            all_tags.append(tg)
                    if active_tag and active_tag not in tags:
                        continue
                    posts.append({
                        "title": f"{clean_seal} ({qty:g} {unit}) - уплотнитель перехода трубы",
                        "parent": clean_seal,
                        "attr": clean_seal,
                        "val": f"{qty:g} {unit}",
                        "body_html": (
                            f"Отдельная позиция <b>{html.escape(clean_seal)}</b> ({qty:g} {unit}): "
                            "до заказа проверьте фактический диаметр обеих труб (х/ц и ПНД) и число вводов, "
                            "чтобы не смешать штучные уплотнители узла с погонажем трубы."
                        ),
                        "tags": tags,
                    })
                    continue

                if re.search(r"(резервная\s+труба|труба\s+пнд|тр\.\s*пнд|труба\s+гофр|труба\s+двустен)", raw_nm, re.I):
                    clean_pipe = re.sub(r"\s*[/,]?\s*\bl\s*=\s*$", "", raw_nm, flags=re.I).strip()
                    prev_parent = clean_pipe
                    tags = ["трубы-и-трассы", "эс-0-4-кв", "спецификация-рд"]
                    for tg in tags:
                        if tg not in all_tags:
                            all_tags.append(tg)
                    if active_tag and active_tag not in tags:
                        continue
                    posts.append({
                        "title": f"{clean_pipe} ({qty:g} {unit}) - защитная кабельная труба",
                        "parent": clean_pipe,
                        "attr": clean_pipe,
                        "val": f"{qty:g} {unit}",
                        "body_html": (
                            f"Закупаемая позиция <b>{html.escape(clean_pipe)}</b> длиной <b>{qty:g} {unit}</b> "
                            "для прокладки и резервирования кабельных линий ЭС 0.4 кВ в грунте и переходах; "
                            "хвост <code>L=</code> очищен, поиск поставщика идёт напрямую по марке и диаметру трубы."
                        ),
                        "tags": tags,
                    })
                    continue

                if TOLERANCE_RE.search(raw_nm) or attr_rx.search(raw_nm):
                    low = f"{raw_nm} {prev_parent}".lower()
                    tags = ["спецификация-рд", "инженерный-разбор"]
                    if "sn" in low or "ø" in low or "d" in low:
                        tags.append("трубы-и-трассы")
                    if "кабел" in low or "ввг" in low or "пвбш" in low or "дгу" in low:
                        tags.append("эс-0-4-кв")
                    if "анкер" in low or "утеплит" in low or "фасад" in low or "этаж" in low:
                        tags.append("фасад-нвф")
                    if TOLERANCE_RE.search(raw_nm):
                        tags.append("допуски-пто")
                    for tg in tags:
                        if tg not in all_tags:
                            all_tags.append(tg)
                    if active_tag and active_tag not in tags:
                        continue
                    posts.append({
                        "title": f"{raw_nm} ({qty:g} {unit}) -> {prev_parent[:64]}",
                        "parent": prev_parent,
                        "attr": raw_nm,
                        "val": f"{qty:g} {unit}",
                        "tags": tags,
                    })
                else:
                    prev_parent = raw_nm

            tag_links = "<a href='/blog/' style='padding:5px 10px;border-radius:999px;border:1px solid #334155;color:#e2e8f0;text-decoration:none;'>#все</a>"
            for tg in all_tags:
                mark = "background:#0f766e;border-color:#14b8a6;" if tg == active_tag else "background:#0f172a;border-color:#334155;"
                tag_links += f"<a href='/blog/?tag={html.escape(tg)}' style='padding:5px 10px;border-radius:999px;border:1px solid;{mark}color:#e2e8f0;text-decoration:none;'>#{html.escape(tg)}</a>"

            cards_html = ""
            for p_item in posts[:40]:
                t_badges = " ".join(
                    f"<a href='/blog/?tag={html.escape(t)}' style='font-size:11px;color:#38bdf8;text-decoration:none;margin-right:8px;'>#{html.escape(t)}</a>"
                    for t in p_item["tags"]
                )
                from urllib.parse import quote as _urlq
                pair_txt = f"{p_item['attr']} {p_item['parent']}"
                diameters = re.findall(r'(?:[øØdD]\s*\d+(?:[.,]\d+)?|\bM\d+(?:x\d+)?|\bМ\d+(?:х\d+)?)', pair_txt)
                sizes = re.findall(r'\b\d+(?:[.,]\d+)?\s*(?:[xх×]\s*\d+(?:[.,]\d+)?)+\b', pair_txt)
                d_str = ', '.join(dict.fromkeys(diameters)) or '-'
                s_str = ', '.join(dict.fromkeys(sizes)) or '-'
                buy_href = f"/partner-league/?q={_urlq(p_item['parent'][:64])}"
                meta_row = (
                    f"<div data-diameters='{html.escape(d_str)}' data-sizes='{html.escape(s_str)}' "
                    "style='margin:8px 0;font-size:12px;color:#94a3b8;display:flex;gap:12px;flex-wrap:wrap;align-items:center;'>"
                    f"<span><b>diameters:</b> {html.escape(d_str)}</span>"
                    f"<span><b>sizes:</b> {html.escape(s_str)}</span>"
                    f"<a href='{buy_href}' style='margin-left:auto;padding:5px 10px;border-radius:7px;"
                    "background:#0f766e;color:#fff;text-decoration:none;font-weight:700;'>Найти и купить -></a></div>"
                )
                low_p = f"{p_item['attr']} {p_item['parent']}".lower()
                if any(k in low_p for k in ("кабел", "ввг", "пвбш", "sn", "ø", "дгу", "труб", "пнд")):
                    svg_box = (
                        "<svg class='fm-corridor' viewBox='0 0 360 74' style='width:100%;max-width:360px;height:74px;display:block;margin:8px 0;background:#060c1a;border:1px solid #1e293b;border-radius:8px;'>"
                        "<rect x='0' y='46' width='360' height='28' fill='#1e293b'/>"
                        "<line x1='16' y1='42' x2='344' y2='42' stroke='#f59e0b' stroke-width='2' stroke-dasharray='5 5'/>"
                        "<line class='fm-flow' x1='16' y1='58' x2='344' y2='58' stroke='#38bdf8' stroke-width='2.4'/>"
                        "<text x='16' y='20' fill='#94a3b8' font-size='11'>Коридор ЭС 0.4 кВ: грунт / лента / труба</text></svg>"
                    )
                else:
                    svg_box = (
                        "<svg class='fm-corridor' viewBox='0 0 360 74' style='width:100%;max-width:360px;height:74px;display:block;margin:8px 0;background:#060c1a;border:1px solid #1e293b;border-radius:8px;'>"
                        "<rect x='14' y='14' width='56' height='46' fill='#334155'/>"
                        "<rect x='74' y='14' width='84' height='46' fill='#78350f'/>"
                        "<line class='fm-flow' x1='174' y1='62' x2='174' y2='12' stroke='#38bdf8' stroke-width='2.4'/>"
                        "<rect x='190' y='14' width='34' height='46' fill='#0f766e'/>"
                        "<text x='234' y='41' fill='#94a3b8' font-size='11'>НВФ / крепёж</text></svg>"
                    )
                body_txt = p_item.get("body_html") or (
                    f"Параметр <b>{html.escape(p_item['attr'])}</b> со значением <b>{html.escape(p_item['val'])}</b> "
                    f"относится к родительской позиции <b>{html.escape(p_item['parent'])}</b>: "
                    "в КС-2 и закупке он не дублируется отдельной строкой, а сохраняет инженерную связь расчёта."
                )
                body_txt = p_item.get("body_html") or (
                    f"Параметр <b>{html.escape(p_item['attr'])}</b> со значением <b>{html.escape(p_item['val'])}</b> "
                    f"относится к родительской позиции <b>{html.escape(p_item['parent'])}</b>: "
                    "в КС-2 и закупке он не дублируется отдельной строкой, а сохраняет инженерную связь расчёта."
                )
                cards_html += (
                    "<article style='padding:16px;border-radius:12px;background:#0b1222;border:1px solid #1e293b;'>"
                    f"<h2 style='margin:0 0 6px;font-size:16px;color:#f8fafc;'>{html.escape(p_item['title'])}</h2>"
                    f"<p style='margin:0 0 10px;font-size:13px;color:#cbd5e1;line-height:1.55;'>{body_txt}</p>"
                    f"{svg_box}{meta_row}<div>{t_badges}</div></article>"
                )

            if not cards_html:
                cards_html = (
                    "<article style='padding:18px;border-radius:12px;background:#0b1222;border:1px solid #1e293b;color:#94a3b8;'>"
                    "Пока нет опубликованных разборов по выбранному тегу - загрузите лист РД через "
                    "<a href='/intake/' style='color:#38bdf8;'>/intake/</a>, и атрибуты автоматически соберутся в посты."
                    "</article>"
                )

            kw_meta = ", ".join(all_tags) or "спецификация рд, инженерный разбор, сметы, пто"
            page = (
                "<!doctype html><html lang='ru'><head><meta charset='utf-8'>"
                "<meta name='viewport' content='width=device-width,initial-scale=1'>"
                "<style>.fm-flow{stroke-dasharray:8 6;animation:fmDash 1.8s linear infinite;}.fm-corridor:hover .fm-flow{stroke:#34d399;stroke-width:3;}@keyframes fmDash{to{stroke-dashoffset:-28;}}@media (prefers-reduced-motion:reduce){.fm-flow{animation:none!important;}}</style><title>Многое к одному - инженерный блог и SEO-разборы РД | FM</title>"
                "<meta name='description' content='Публичный блог инженерных связей: как атрибуты, длины, жёсткость труб и допуски из РД сходятся к одной позиции.'>"
                f"<meta name='keywords' content='{html.escape(kw_meta)}'>"
                "</head><body style='margin:0;background:#050914;color:#e2e8f0;font-family:system-ui,sans-serif;padding:24px;'>"
                "<main style='max-width:920px;margin:0 auto;display:grid;gap:14px;'>"
                "<header style='display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;'>"
                "<div><h1 style='margin:0;font-size:22px;color:#f8fafc;'>Многое к одному</h1>"
                "<div style='font-size:13px;color:#94a3b8;margin-top:4px;'>Открытый блог для гостей: атрибуты и инженерные мысли с SEO-тегами</div></div>"
                "<div style='display:flex;gap:8px;flex-wrap:wrap;'>"
                "<a href='/new-client/' style='padding:7px 12px;border-radius:8px;background:#0f766e;color:#fff;text-decoration:none;font-size:12px;font-weight:700;'>Проверить свой лист</a>"
                "<a href='/api/seo-kb/' style='padding:7px 12px;border-radius:8px;border:1px solid #334155;color:#cbd5e1;text-decoration:none;font-size:12px;'>JSON /api/seo-kb/</a>"
                "</div></header>"
                f"<nav style='display:flex;gap:8px;flex-wrap:wrap;font-size:12px;'>{tag_links}</nav>"
                f"<section style='display:grid;gap:12px;'>{cards_html}</section>"
                "</main></body></html>"
            )
            res = HttpResponse(page)
            res["Cache-Control"] = "no-store"
            return res

        if request.path == "/api/fm-license/":
            import json as _json
            from datetime import date as _date
            from django.http import JsonResponse
            lp = Path("storage_control/data/fm_license.json")
            data = _json.loads(lp.read_text(encoding="utf-8")) if lp.is_file() else {"cube": "FM", "status": "missing"}
            exp = str(data.get("valid_until") or "")
            data["licensed"] = data.get("status") == "active" and (not exp or exp >= _date.today().isoformat())
            return JsonResponse(data)

        if request.path == "/api/seo-kb/":
            from django.http import JsonResponse
            from storage_control.services.floor_sanity_engine import TOLERANCE_RE

            attr_rx = re.compile(
                r"(^\s*[lh]\s*=\s*[\d.,]*\.?\s*$|"
                r"^\s*[øØdD]\s*\d+[,\s]*l\s*=\s*$|"
                r"^\s*sn\d+[,\s]*\d+\s*[нНnN]|"
                r"\bl\s*=\s*$)",
                re.I,
            )
            site_qa = []
            blog_cases = []
            book_entries = []
            prev_parent = "Общие данные раздела"

            for r in PurchaseRequest.objects.all().order_by("id")[:200]:
                raw_nm = _strip_prefix(r.material_name or "").strip()
                if not raw_nm:
                    continue
                qty = float(r.required_qty or 0.0)
                unit = r.unit or "шт."
                if TOLERANCE_RE.search(raw_nm) or attr_rx.search(raw_nm):
                    entry = {
                        "parent_item": prev_parent,
                        "raw_attr": raw_nm,
                        "value": f"{qty:g} {unit}",
                    }
                    book_entries.append(entry)
                    site_qa.append({
                        "q": f"Что означает параметр «{raw_nm}» ({qty:g} {unit}) у позиции «{prev_parent[:60]}»?",
                        "a": f"Атрибут геометрии, жёсткости или допуска из спецификации РД ({qty:g} {unit}); не осмечивается отдельной строкой КС-2, а уточняет расчёт родительской позиции.",
                    })
                    if len(blog_cases) < 25:
                        blog_cases.append({
                            "title": f"Разбор спецификации: {raw_nm} -> {prev_parent[:48]}",
                            "trace": entry,
                        })
                else:
                    prev_parent = raw_nm

            return JsonResponse({
                "ok": True,
                "site": site_qa[:40],
                "blog": blog_cases,
                "book": book_entries[:80],
            })

        if request.path.startswith("/ks2-ks3/"):
            from django.http import HttpResponse
            from storage_control.models import MaterialPriceCatalog
            from storage_control.services.fleet_standby_dispatcher import get_fleet_state
            from storage_control.services.floor_sanity_engine import TOLERANCE_RE

            q_cid = (request.GET.get("client_id") or "").strip()
            cid = int(q_cid) if q_cid.isdigit() else int(get_fleet_state().get("active_id") or 0)
            frag_re = re.compile(
                r"(^\s*[lh]\s*=\s*[\d.,]*\.?\s*$|"
                r"^\s*[øØdD]\s*\d+[,\s]*l\s*=\s*$|"
                r"^\s*sn\d+[,\s]*\d+\s*[нНnN]|"
                r"\bl\s*=\s*$)",
                re.I,
            )
            cat = []
            for c_obj in MaterialPriceCatalog.objects.all()[:300]:
                cname = f"{getattr(c_obj, 'canonical_name', '')} {getattr(c_obj, 'keyword', '')}".strip().lower()
                cprice = float(getattr(c_obj, "base_price", 0) or getattr(c_obj, "analog_price", 0) or 0)
                if cname and cprice > 0:
                    cat.append((cname, cprice))

            trs = ""
            total_sum = 0.0
            idx_num = 0
            if cid > 0:
                for r in PurchaseRequest.objects.filter(material_name__startswith=f"[#{cid} ").order_by("id")[:120]:
                    clean = _strip_prefix(r.material_name)
                    if not clean or clean.startswith("[+ЛОГИКА] "):
                        continue
                    if clean.startswith("[ЛИСТ] "):
                        clean = clean[7:].strip()
                    if _is_stamp_line(clean) or TOLERANCE_RE.search(clean) or frag_re.search(clean):
                        continue
                    qty = float(r.required_qty or 0.0)
                    unit = r.unit or "шт."
                    low = clean.lower()
                    rate = next((pr for nm, pr in cat if any(w in low for w in nm.split() if len(w) >= 4)), 0.0)
                    row_sum = round(qty * rate, 2)
                    total_sum += row_sum
                    idx_num += 1
                    trs += (
                        "<tr style='border-bottom:1px solid #1e293b;'>"
                        f"<td style='padding:8px;color:#64748b;'>{idx_num}</td>"
                        f"<td style='padding:8px;color:#e2e8f0;'>{html.escape(clean)}</td>"
                        f"<td style='padding:8px;text-align:center;color:#38bdf8;'>{html.escape(unit)}</td>"
                        f"<td style='padding:8px;text-align:right;'>{qty:g}</td>"
                        f"<td style='padding:8px;text-align:right;'>{rate:g} &#8381;</td>"
                        f"<td style='padding:8px;text-align:right;font-weight:700;'>{row_sum:,.2f} &#8381;</td></tr>"
                    ).replace(",", " ")

            if not trs:
                trs = (
                    "<tr><td colspan='6' style='padding:14px;color:#94a3b8;text-align:center;'>"
                    "По активному объекту нет чистых позиций - заглушка 3200 &#8381; и обрывки L=/h=/SN отключены."
                    "</td></tr>"
                )
            title_txt = f"КС-2 и КС-3 - Объект #{cid}" if cid > 0 else "КС-2 и КС-3 - Нет активного объекта"
            res = HttpResponse(
                "<!doctype html><html lang='ru'><head><meta charset='utf-8'>"
                "<meta name='viewport' content='width=device-width,initial-scale=1'>"
                f"<title>{title_txt}</title></head>"
                "<body style='margin:0;background:#050914;color:#e2e8f0;font-family:system-ui;padding:22px;'>"
                "<div style='max-width:1060px;margin:auto;'>"
                f"<h1 style='margin:0 0 12px;font-size:19px;'>{title_txt}</h1>"
                "<table style='width:100%;border-collapse:collapse;font-size:13px;background:#0b1222;border:1px solid #1e293b;'>"
                "<thead><tr style='background:#0f172a;color:#94a3b8;text-align:left;'>"
                "<th style='padding:8px;'>№</th><th style='padding:8px;'>Вид работ / материал</th>"
                "<th style='padding:8px;text-align:center;'>Ед.</th><th style='padding:8px;text-align:right;'>Объём</th>"
                "<th style='padding:8px;text-align:right;'>Расценка</th><th style='padding:8px;text-align:right;'>Стоимость</th></tr></thead>"
                f"<tbody>{trs}</tbody></table>"
                f"<div style='margin-top:10px;text-align:right;font-size:15px;font-weight:800;color:#34d399;'>Итого (без НДС): {total_sum:,.2f} &#8381;</div>"
                "</div></body></html>".replace(",", " ")
            )
            res["Cache-Control"] = "no-store"
            return res

        from storage_control.services.floor_sanity_engine import install_purchase_request_guard
        install_purchase_request_guard()
        if request.path.startswith("/site-compass/"):
            resp = self.get_response(request)
            ctype = resp.get("Content-Type", "")
            if resp.status_code == 200 and "text/html" in ctype and not getattr(resp, "streaming", False):
                from storage_control.models import Document
                from storage_control.services.fleet_standby_dispatcher import get_fleet_state
                q_cid = (request.GET.get("client_id") or "").strip()
                cid = int(q_cid) if q_cid.isdigit() else int(get_fleet_state().get("active_id") or 0)
                active_album = ""
                if cid > 0:
                    prof = PortalComposerProfile.objects.filter(id=cid).first()
                    doc_obj = Document.objects.order_by("-id").first()
                    if doc_obj and getattr(doc_obj, "title", ""):
                        cnt_rows = PurchaseRequest.objects.filter(material_name__startswith=f"[#{cid} ").count()
                        active_album = f"{doc_obj.title} ({cnt_rows})"
                    elif prof and prof.customer_name:
                        active_album = f"Объект #{cid}: {prof.customer_name[:64]}"
                replacement = active_album or "Ожидание альбома активного объекта (0)"
                html_txt = resp.content.decode("utf-8", errors="ignore")
                html_txt = re.sub(
                    r"75-24\.0454[^\s<]*\.pdf(?:\s*\(\d+\))?",
                    html.escape(replacement),
                    html_txt,
                    flags=re.I,
                )
                resp.content = html_txt.encode("utf-8")
                if "Content-Length" in resp:
                    resp["Content-Length"] = str(len(resp.content))
                resp["Cache-Control"] = "no-store"
            return resp

        if request.path == "/static/fm_foreman_festival.js":
            from django.http import HttpResponse
            jf = Path("storage_control/static/fm_foreman_festival.js")
            rj = HttpResponse(jf.read_bytes() if jf.is_file() else b"", content_type="application/javascript; charset=utf-8")
            rj["Cache-Control"] = "no-store"
            return rj

        if request.path == "/static/fm_new_client_autofill.js":
            from django.http import HttpResponse
            jf = Path("storage_control/static/fm_new_client_autofill.js")
            rj = HttpResponse(jf.read_bytes() if jf.is_file() else b"", content_type="application/javascript; charset=utf-8")
            rj["Cache-Control"] = "no-store"
            return rj

        if request.path.startswith("/new-client/"):
            resp = self.get_response(request)
            ctype = resp.get("Content-Type", "")
            if resp.status_code == 200 and "text/html" in ctype and not getattr(resp, "streaming", False):
                tag = b"<script src='/static/fm_new_client_autofill.js?v=1'></script>"
                if b"fm_new_client_autofill.js" not in resp.content:
                    cb = b"</body>"
                    resp.content = resp.content.replace(cb, tag + cb, 1) if cb in resp.content else (resp.content + tag)
                    if "Content-Length" in resp:
                        resp["Content-Length"] = str(len(resp.content))
                resp["Cache-Control"] = "no-store"
            return resp

        if request.path == "/foreman-lab/" and not request.GET.get("wagon"):
            resp = self.get_response(request)
            ctype = resp.get("Content-Type", "")
            if resp.status_code == 200 and "text/html" in ctype and not getattr(resp, "streaming", False):
                html_txt = resp.content.decode("utf-8", errors="ignore")
                bad_fl = re.compile(
                    r"(min\s*[≥>=]|отклонение от|шаг крепления|выполнить с шагом|"
                    r"высота типового|этажного здания|>\s*[35]\s*\(на)",
                    re.I,
                )
                html_txt = re.sub(
                    r"<(li|div|p|tr)\b[^>]*>(?:(?!</?\1\b)[\s\S])*?</\1>",
                    lambda m: "" if bad_fl.search(m.group(0)) else m.group(0),
                    html_txt,
                    flags=re.I,
                )
                html_txt = re.sub(
                    r"([^<>]*(?:анкер|EJOT)[^<>]*?[—-]\s*[\d\s.,]+)\s+[ТT]\b",
                    r"\1 шт.",
                    html_txt,
                    flags=re.I,
                )
                html_txt = re.sub(
                    r"([^<>]*(?:утеплит|минват)[^<>]*?плотность[^<>]*?[—-]\s*[\d\s.,]+\s*кг)",
                    r"\1/м³ (проверить площадь м²)",
                    html_txt,
                    flags=re.I,
                )
                resp.content = html_txt.encode("utf-8")
                if "Content-Length" in resp:
                    resp["Content-Length"] = str(len(resp.content))
                ftag = chr(60) + "script src='/static/fm_foreman_festival.js?v=1'" + chr(62) + chr(60) + "/script" + chr(62)
                close_b = chr(60) + "/body" + chr(62)
                if close_b in html_txt:
                    html_txt = html_txt.replace(close_b, ftag + close_b, 1)
                else:
                    html_txt = html_txt + ftag
                resp.content = html_txt.encode("utf-8")
                if "Content-Length" in resp:
                    resp["Content-Length"] = str(len(resp.content))
                resp["Cache-Control"] = "no-store"
            return resp

        if request.path.startswith("/hub/"):
            resp = self.get_response(request)
            ctype = resp.get("Content-Type", "")
            if resp.status_code == 200 and "text/html" in ctype and not getattr(resp, "streaming", False):
                from urllib.parse import quote
                from storage_control.services.floor_sanity_engine import TOLERANCE_RE
                html_txt = resp.content.decode("utf-8", errors="ignore")
                bad_hub_rx = re.compile(
                    r"(этажного здания|высота типового|отклонение от|шаг крепления|"
                    r"выполнить с шагом|min\s*[≥>=]|>\s*[35]\s*\(на)",
                    re.I,
                )
                floors_m = re.search(r"(\d+)\s*-?\s*ти\s*этаж", html_txt, re.I)
                h_bld_m = re.search(r"этажного здания[\s\S]{0,80}?(\d+(?:[.,]\d+)?)\s*м", html_txt, re.I)
                h_fl_m = re.search(r"высота типового этажа[\s\S]{0,80}?(\d+(?:[.,]\d+)?)\s*м", html_txt, re.I)
                tol_count = 0

                def _clean_hub_row(m):
                    nonlocal tol_count
                    blk = m.group(0)
                    if TOLERANCE_RE.search(blk) or bad_hub_rx.search(blk):
                        tol_count += 1
                        return ""
                    if "<a " not in blk.lower():
                        plain = re.sub(r"<[^>]+>", " ", blk)
                        plain = re.sub(r"\s+", " ", plain).strip()
                        if len(plain) >= 4:
                            is_node = bool(re.search(r"(^|\s)оц-\d+", plain, re.I))
                            target = "/wagon/3/" if is_node else f"/partner-league/?q={quote(plain[:60])}"
                            blk = re.sub(
                                r"^(<(?:div|tr|li)\b[^>]*>)([\s\S]*)(</(?:div|tr|li)>)$",
                                lambda xm: f"{xm.group(1)}<a href='{target}' style='color:inherit;text-decoration:none;display:flex;justify-content:space-between;width:100%;'>{xm.group(2)}</a>{xm.group(3)}",
                                blk,
                                flags=re.I,
                            )
                    return blk

                html_txt = re.sub(
                    r"<(tr|li|div|p)\b[^>]*>(?:(?!</?\1\b)[\s\S])*?</\1>",
                    _clean_hub_row,
                    html_txt,
                    flags=re.I,
                )
                parts = []
                if floors_m:
                    parts.append(f"Этажность: {floors_m.group(1)} эт.")
                if h_bld_m:
                    parts.append(f"Высота здания: {h_bld_m.group(1)} м")
                if h_fl_m:
                    parts.append(f"Типовой этаж: {h_fl_m.group(1)} м")
                if tol_count:
                    parts.append(f"Скрыто обрывков и допусков ПТО: {tol_count}")
                summary_txt = " - ".join(parts) if parts else "Обрывки примечаний отфильтрованы"
                yozhik_hub = (
                    "<div id='fm-hub-yozhik' style='margin:10px 16px;padding:10px 14px;background:#0b1222;"
                    "border:1px solid #0f766e;border-radius:10px;color:#e2e8f0;font-family:system-ui;font-size:12px;"
                    "display:flex;gap:12px;align-items:center;flex-wrap:wrap;justify-content:space-between;'>"
                    f"<span><b style='color:#34d399;'>Ёжик - паспорт и ясность:</b> {html.escape(summary_txt)}</span>"
                    "<span style='display:flex;gap:8px;flex-wrap:wrap;'>"
                    "<a href='/export/aosr/?format=ojr' style='color:#93c5fd;font-weight:700;'>Допуски в ОЖР / ПТО -></a>"
                    "<a href='/partner-league/' style='color:#38bdf8;font-weight:700;'>Закупка ТМЦ -></a>"
                    "<a href='/wagon/3/' style='color:#fbbf24;font-weight:700;'>Узлы прорабу -></a></span></div>"
                )
                mb = re.search(r"<body[^>]*>", html_txt, flags=re.I)
                if mb and "fm-hub-yozhik" not in html_txt:
                    html_txt = html_txt[: mb.end()] + yozhik_hub + html_txt[mb.end() :]
                resp.content = html_txt.encode("utf-8")
                if "Content-Length" in resp:
                    resp["Content-Length"] = str(len(resp.content))
                resp["Cache-Control"] = "no-store"
            return resp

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
                src_txt = f"SHEET: {ev['sources']['SHEET']} - ENGINE: {ev['sources']['ENGINE']} - MISSING: {ev['sources']['MISSING']}"
                if not raw_list:
                    _ht = resp.content.decode("utf-8", errors="ignore")
                    _ht = _ht.replace("Новый объект (90 м²)", "Ожидание нового объекта")
                    _ht = _ht.replace("Тула и Тульская область (коммерч. индекс ТЕР-71)", "Регион не выбран")
                    _ht = re.sub(r"701[\s, ]*417(?:\s|&nbsp;|\xa0)*(?:₽|&#8381;|&#x20bd;)", "0 ₽", _ht, flags=re.I)
                    resp.content = _ht.encode("utf-8")
                bar = (
                    "<div id='fm-engine-analytics' style='margin:10px 14px;padding:10px 14px;background:#0b1222;"
                    "border:1px solid #0f766e;border-radius:10px;color:#e2e8f0;font-family:system-ui;font-size:12px;'>"
                    f"<b style='color:#34d399;'>Аналитика движка (#{m_cid or '-'}):</b> "
                    f"[{html.escape(units_txt)}] [{src_txt}] ПТО: {len(ev['pto_items'])}</div>"
                ).encode("utf-8")
                m_body = re.search(rb"<body[^>]*>", resp.content, flags=re.I)
                if m_body:
                    resp.content = resp.content[: m_body.end()] + bar + resp.content[m_body.end() :]
                else:
                    resp.content = bar + resp.content
                if "Content-Length" in resp:
                    resp["Content-Length"] = str(len(resp.content))
                resp["Cache-Control"] = "no-store"
            return resp

        if request.path == "/static/fm_pl_nodes.js":
            from django.http import HttpResponse
            js_file = Path("storage_control/static/fm_pl_nodes.js")
            body_js = js_file.read_bytes() if js_file.is_file() else b""
            r_js = HttpResponse(body_js, content_type="application/javascript; charset=utf-8")
            r_js["Cache-Control"] = "no-store"
            return r_js

        if request.path == "/api/partner-nodes-1c/":
            import hashlib as _hl
            import json as _json
            from django.http import JsonResponse

            inbox_p = Path("storage_control/data/prorab_nodes_inbox.json")
            nodes_data = _json.loads(inbox_p.read_text(encoding="utf-8")) if inbox_p.is_file() else []
            buy_data = []
            for r in PurchaseRequest.objects.all().order_by("id")[:120]:
                nm = _strip_prefix(r.material_name or "").strip()
                if not nm or re.search(r"(^|\s)оц-\d+", nm, re.I):
                    continue
                h6 = _hl.sha1(nm.lower().encode("utf-8")).hexdigest()[:6].upper()
                buy_data.append({
                    "fm_id": f"FM-MAT-{h6}",
                    "name": nm,
                    "qty": float(r.required_qty or 0.0),
                    "unit": r.unit or "шт.",
                })
            return JsonResponse({"ok": True, "integration": "1C / Partner Hub", "buy_items": buy_data, "prorab_nodes": nodes_data})

        if request.path.startswith("/wagon/3/"):
            from storage_control.services.prorab_nodes_handler import inject_wagon3_nodes
            return inject_wagon3_nodes(request, self.get_response(request))

        if request.path.startswith("/partner-league/") and not request.GET.get("wagon"):
            import hashlib as _hl
            import json as _json
            resp = self.get_response(request)
            ctype = resp.get("Content-Type", "")
            if resp.status_code == 200 and "text/html" in ctype and not getattr(resp, "streaming", False):
                from storage_control.services.floor_sanity_engine import TOLERANCE_RE
                html_txt = resp.content.decode("utf-8", errors="ignore")
                bad_row_rx = re.compile(
                    r"(этажного здания|высота типового|отклонение от|шаг крепления|"
                    r"выполнить с шагом|min\s*[≥>=]|>\s*[35]\s*\(на)",
                    re.I,
                )
                node_row_rx = re.compile(r"(^|[>\s])(ОЦ-\d+[^<]*)", re.I)
                extracted_nodes = []

                def _filter_row(m):
                    tr = m.group(0)
                    if TOLERANCE_RE.search(tr) or bad_row_rx.search(tr):
                        return ""
                    nm = node_row_rx.search(tr)
                    if nm and "<td" in tr.lower():
                        node_title = re.sub(r"\s+", " ", nm.group(2)).strip()
                        qm = re.search(r"([\d.,]+\s*(?:шт\.?|м2|м²|м|кг|т))", tr, re.I)
                        h6 = _hl.sha1(node_title.lower().encode("utf-8")).hexdigest()[:6].upper()
                        extracted_nodes.append({
                            "fm_id": f"FM-NOD-{h6}",
                            "title": node_title,
                            "qty": qm.group(1) if qm else "по РД",
                            "prep": "Разметить ось примыкания, выставить подмости/леса, очистить и прогрунтовать основание, подготовить крепёж FM-FST и изоляцию FM-INS.",
                            "decision": "Собрать узел по листу ОЦ до навески облицовки; выполнить фотофиксацию скрытых элементов и закрыть АОСР (344/пр).",
                        })
                        return ""
                    return tr

                html_txt = re.sub(r"<tr\b[^>]*>[\s\S]*?</tr>", _filter_row, html_txt, flags=re.I)
                html_txt = re.sub(
                    r"(<tr\b[^>]*>[\s\S]*?(?:анкер|EJOT)[\s\S]*?>\s*[\d\s.,]+)\s+[ТT](\s*<)",
                    r"\1 шт.\2",
                    html_txt,
                    flags=re.I,
                )
                if extracted_nodes:
                    inbox_p = Path("storage_control/data/prorab_nodes_inbox.json")
                    inbox_p.parent.mkdir(parents=True, exist_ok=True)
                    from storage_control.services.fleet_standby_dispatcher import get_fleet_state as _gfs
                    _cid_k = str(int(_gfs().get("active_id") or 0))
                    _cur_map = _json.loads(inbox_p.read_text(encoding="utf-8")) if inbox_p.is_file() else {}
                    if not isinstance(_cur_map, dict):
                        _cur_map = {}
                    _cur_map[_cid_k] = extracted_nodes
                    inbox_p.write_text(_json.dumps(_cur_map, ensure_ascii=False, indent=2), encoding="utf-8")

                top_info = (
                    "<div style='margin:8px 16px;padding:8px 12px;background:#0b1222;border:1px solid #0f766e;"
                    "border-radius:9px;font-family:system-ui;font-size:12px;color:#e2e8f0;display:flex;gap:12px;flex-wrap:wrap;'>"
                    f"<span>Узлы ОЦ перенесены прорабу (с подготовкой и решением): <b>{len(extracted_nodes)}</b></span>"
                    "<a href='/wagon/3/' style='color:#60a5fa;font-weight:700;'>Открыть у прораба (Вагон 3) -></a>"
                    "<a href='/api/partner-nodes-1c/' style='color:#34d399;font-weight:700;'>Выгрузка JSON для 1С / партнёров</a></div>"
                )
                q_filter = (request.GET.get("q") or "").strip()
                if q_filter:
                    q_toks = [t for t in re.findall(r"[a-zа-я0-9ø]+", q_filter.lower().replace("х", "x")) if len(t) >= 3]
                    if q_toks:
                        def _keep_q_row(m):
                            tr_s = m.group(0)
                            if "<th" in tr_s.lower():
                                return tr_s
                            low_tr = re.sub(r"<[^>]+>", " ", tr_s).lower().replace("х", "x")
                            return tr_s if all(tok in low_tr for tok in q_toks[:3]) else ""
                        html_txt = re.sub(r"<tr\b[^>]*>[\s\S]*?</tr>", _keep_q_row, html_txt, flags=re.I)
                    top_info = (
                        "<div style='margin:8px 16px;padding:7px 12px;background:#082f49;border:1px solid #0284c7;"
                        "border-radius:8px;font-family:system-ui;font-size:12px;color:#e2e8f0;display:flex;gap:12px;align-items:center;'>"
                        f"<span>Фильтр по переходу из блога: <b>{html.escape(q_filter)}</b></span>"
                        "<a href='/partner-league/' style='color:#38bdf8;font-weight:700;'>Сбросить и показать все позиции</a></div>"
                    ) + top_info
                from storage_control.services.fleet_standby_dispatcher import get_fleet_state as _pl_gfs
                from storage_control.services.pin_card_addon import build_pin_addon, render_pin_card_html
                _pl_cid = int(_pl_gfs().get("active_id") or 0)
                pin_cards_html = []

                def _extract_pin_row(m):
                    tr_s = m.group(0)
                    if "<th" in tr_s.lower():
                        return tr_s
                    plain_tr = re.sub(r"<[^>]+>", " ", tr_s)
                    plain_tr = re.sub(r"\s+", " ", plain_tr).strip()
                    src_only = re.split(r"Цена не подтверждена|Подбор аналога", plain_tr, maxsplit=1)[0].strip()
                    qm = re.search(r"(\d+(?:[.,]\d+)?)\s*(шт\.?|м3|м³|м2|м²|м|кг|т)\b", plain_tr, re.I)
                    q_num = float(qm.group(1).replace(",", ".")) if qm else 0.0
                    q_unit = qm.group(2) if qm else ""
                    addon = build_pin_addon(src_only, q_num, q_unit)
                    if addon:
                        pin_cards_html.append(render_pin_card_html(addon, _pl_cid))
                        return ""
                    return tr_s

                html_txt = re.sub(r"<tr\b[^>]*>[\s\S]*?</tr>", _extract_pin_row, html_txt, flags=re.I)
                if pin_cards_html:
                    top_info = top_info + "<div style='margin:8px 16px;'>" + "".join(pin_cards_html) + "</div>"
                from storage_control.services.partner_pool_router import build_partner_pool_panel
                top_info = top_info + build_partner_pool_panel(html_txt)
                mb = re.search(r"<body[^>]*>", html_txt, flags=re.I)
                if mb:
                    html_txt = html_txt[: mb.end()] + top_info + html_txt[mb.end() :]
                resp.content = html_txt.encode("utf-8")
                if "Content-Length" in resp:
                    resp["Content-Length"] = str(len(resp.content))
                resp["Cache-Control"] = "no-store"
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
