import html
import re
from django.http import HttpResponse, HttpResponseForbidden
from django.middleware.csrf import get_token
from django.shortcuts import redirect
from storage_control.client_access_adaptive import verify_client_access_token
from storage_control.models import (
    KeyChangeAuditLog,
    PortalComposerProfile,
    PurchaseRequest,
)
from storage_control.services.finishing_estimator_yozhik import (
    build_house_finishing_kp,
)
from storage_control.site_issue_resolver import _is_stamp_line, _strip_prefix

CJK_RE = re.compile(r"[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff]+")
EXTRA_STAMP_RE = re.compile(
    r"(кол\.уч|согласовано|проверил|н\.контр|разраб\.|tebnodi|взам\.\s*инв|подп\.\s*дата|общество с ограниченной|расположенного по адресу|изм\.\s*№\s*док|\d{2}\.\d{2}\.\d{4}\s+б/н|главный инженер|генеральный директор|лист листов|разрешение обозначение|наименование\s*$|объекта\s*$|строительства\s*$|платонов)",
    re.I,
)
TYPE_CODE_RE = re.compile(
    r"\b(?:Се|СЕ|Ce|Тип|ТИП)\s*[-:]?\s*[A-Za-zА-Яа-я0-9]{1,8}\b"
)

def _split_ru_and_cjk(text: str) -> tuple[str, str]:
    cjk_parts = CJK_RE.findall(text or "")
    ru_clean = re.sub(r"\s+", " ", CJK_RE.sub(" ", text or "")).strip(" ·,;-")
    return ru_clean, " / ".join(dict.fromkeys(cjk_parts))

def _render_turtle_types_svg(type_items: list[tuple[str, str]], scale: str) -> str:
    shown = (type_items or [("План / лист", "Позиции приняты в расчёт КП")])[:6]
    height = 36 + len(shown) * 28
    bars = []
    for idx, (code, desc) in enumerate(shown):
        y = 30 + idx * 28
        w = max(70, 290 - idx * 32)
        bars.append(
            f"<text x='12' y='{y + 14}' font-size='11' font-weight='700' fill='#0f172a'>{html.escape(code[:12])}</text>"
            f"<rect x='98' y='{y}' width='{w}' height='20' rx='5' fill='#0f766e33' stroke='#0f766e' stroke-width='1.5'/>"
            f"<text x='106' y='{y + 14}' font-size='10' fill='#134e4a'>{html.escape(desc[:42])}</text>"
        )
    return (
        f"<svg viewBox='0 0 460 {height}' width='100%' height='{height}' "
        "style='background:#f8fafc;border:1px solid #cbd5e1;border-radius:10px;font-family:system-ui;'>"
        f"<text x='12' y='18' font-size='10' font-weight='700' fill='#475569'>"
        f"Черепаха · Схема типов макета (M {html.escape(scale)})</text>"
        + "".join(bars)
        + "</svg>"
    )


class ActiveObjectScene:
    def __init__(self, request):
        from storage_control.services.fleet_standby_dispatcher import get_fleet_state
        q_cid = (request.GET.get("client_id") or "").strip()
        q_txt = (request.GET.get("q") or "").strip()
        sess = getattr(request, "session", None)
        mgr_cid = str(sess.get("active_client_id") or "").strip() if sess else ""

        self.client_id = 0
        self.source = "Ожидание запроса клиента или выбора менеджера"
        if q_cid.isdigit() and int(q_cid) > 0:
            self.client_id = int(q_cid)
            self.source = f"Запрос клиента (#{self.client_id})"
        elif q_txt:
            hit = PortalComposerProfile.objects.filter(customer_name__icontains=q_txt).order_by("-id").first()
            if hit:
                self.client_id = hit.id
                self.source = f"Поиск клиента «{q_txt[:32]}»"
        if not self.client_id and mgr_cid.isdigit() and int(mgr_cid) > 0:
            self.client_id = int(mgr_cid)
            self.source = f"Активный объект менеджера (#{self.client_id})"
        if not self.client_id:
            fleet_id = int(get_fleet_state().get("active_id") or 0)
            if fleet_id > 0:
                self.client_id = fleet_id
                self.source = f"Открытый объект состава (#{self.client_id})"

    def render_html(self) -> str:
        from storage_control.ops_models import ObjectStageEvent
        if self.client_id <= 0:
            return (
                "<div id='fm-active-scene' style='margin:12px 0;padding:14px;background:#060c1a;"
                "border:1px dashed #334155;border-radius:12px;color:#94a3b8;font-size:13px;'>"
                f"<b style='color:#38bdf8;'>Сцена пуста · {html.escape(self.source)}.</b> "
                "Как только клиент пришлёт запрос или менеджер выберет объект, Ёжик соберёт его слои по закрытым этапам."
                "</div>"
            )
        events = list(ObjectStageEvent.objects.filter(client_id=self.client_id).order_by("id"))
        pills = "".join(
            f"<div style='padding:8px 11px;border-radius:9px;background:#0f172a;border:1px solid #0f766e;"
            f"font-size:12px;color:#e2e8f0;'><b>Слой {i}</b> · {html.escape(ev.note or ev.stage_action)}</div>"
            for i, ev in enumerate(events, start=1)
        ) or (
            "<div style='padding:9px 11px;border-radius:9px;background:#0f172a;color:#94a3b8;font-size:12px;'>"
            "Этапы ещё не закрыты — слоёв 0.</div>"
        )
        return (
            "<div id='fm-active-scene' style='margin:12px 0;padding:14px;background:#060c1a;"
            "border:1px solid #0f766e;border-radius:12px;'>"
            f"<div style='font-size:12px;font-weight:800;color:#34d399;margin-bottom:8px;'>"
            f"{html.escape(self.source)} · слоёв Ёжика: {len(events)}</div>"
            f"<div style='display:grid;gap:6px;'>{pills}</div></div>"
        )

class KzhClientCabinetMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path.startswith("/partner-league/") and not request.GET.get("wagon"):
            resp = self.get_response(request)
            ctype = resp.get("Content-Type", "")
            if resp.status_code == 200 and "text/html" in ctype and not getattr(resp, "streaming", False):
                import json as _json
                from storage_control.models import MaterialPriceCatalog
                from storage_control.services.floor_sanity_engine import TOLERANCE_RE
                body = resp.content.decode("utf-8", errors="ignore")
                extra_noise = re.compile(r"(шаг крепления|выполнить с шагом|^\s*[35]\s*\(на)", re.I)
                body = re.sub(
                    r"<tr\b[^>]*>[\s\S]*?</tr>",
                    lambda m: "" if (TOLERANCE_RE.search(m.group(0)) or extra_noise.search(m.group(0))) else m.group(0),
                    body,
                    flags=re.I,
                )
                body = re.sub(
                    r"(<tr\b[^>]*>[\s\S]*?(?:анкер|EJOT)[\s\S]*?>\s*[\d\s.,]+)\s+[ТT](\s*<)",
                    r"\1 шт.\2",
                    body,
                    flags=re.I,
                )
                price_map = {}
                for cat_row in MaterialPriceCatalog.objects.all()[:300]:
                    pr = float(getattr(cat_row, "base_price", 0) or getattr(cat_row, "analog_price", 0) or 0)
                    if pr > 0:
                        k_txt = f"{getattr(cat_row, 'keyword', '')} {getattr(cat_row, 'canonical_name', '')}".strip().lower()
                        for tok in re.findall(r"[а-яa-z0-9\-]{4,}", k_txt):
                            price_map.setdefault(tok, pr)
                patch_js = (
                    f"<script>window.__FM_PRICES={_json.dumps(price_map, ensure_ascii=False)};"
                    "document.addEventListener('click',function(e){"
                    "var btn=e.target.closest('button,a');if(!btn)return;"
                    "if((btn.textContent||'').indexOf('Цена')===-1)return;"
                    "var tr=btn.closest('tr');if(!tr)return;"
                    "e.preventDefault();e.stopPropagation();"
                    "var low=(tr.textContent||'').toLowerCase(),found=0;"
                    "Object.keys(window.__FM_PRICES||{}).some(function(k){"
                    "if(low.indexOf(k)!==-1){found=window.__FM_PRICES[k];return true;}return false;});"
                    "var inp=tr.querySelector('input');"
                    "if(inp){if(found>0){inp.value=found;}else{inp.focus();inp.select();}"
                    "inp.dispatchEvent(new Event('input',{bubbles:true}));"
                    "inp.dispatchEvent(new Event('change',{bubbles:true}));}"
                    "},true);</script>"
                )
                body = body.replace("</body>", patch_js + "</body>", 1) if "</body>" in body else (body + patch_js)
                resp.content = body.encode("utf-8")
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
                        if _is_stamp_line(txt) or EXTRA_STAMP_RE.search(txt):
                            continue
                        ru_t, _ = _split_ru_and_cjk(txt)
                        if ru_t:
                            raw_list.append({"name": ru_t, "unit": r.unit or "шт.", "qty": float(r.required_qty or 0.0)})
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

        if request.path == "/foreman-lab/" and not request.GET.get("wagon"):
            resp = self.get_response(request)
            ctype = resp.get("Content-Type", "")
            if resp.status_code == 200 and "text/html" in ctype and not getattr(resp, "streaming", False):
                from storage_control.services.floor_sanity_engine import FASTENER_RE, TOLERANCE_RE
                body = resp.content.decode("utf-8", errors="ignore")
                body = re.sub(
                    r"<(li|div|p|tr)\b[^>]*>[^<]*(?:min\s*[≥>=]|Отклонение от |Шаг крепления|выполнить с шагом|^\s*[35]\s*\(на)[^<]*</\1>",
                    "",
                    body,
                    flags=re.I | re.M,
                )
                body = re.sub(
                    r"([^\n<>]*(?:анкер|EJOT|дюбел|болт|гайк)[^\n<>]*?)\s*[—-]\s*([\d\s.,]+)\s+[ТT]\b",
                    r"\1 — \2 шт.",
                    body,
                    flags=re.I,
                )
                resp.content = body.encode("utf-8")
                if "Content-Length" in resp:
                    resp["Content-Length"] = str(len(resp.content))
                resp["Cache-Control"] = "no-store"
            return resp

        if request.path.startswith("/executive-summary/"):
            resp = self.get_response(request)
            ctype = resp.get("Content-Type", "")
            if resp.status_code == 200 and "text/html" in ctype and not getattr(resp, "streaming", False):
                from storage_control.services.fleet_standby_dispatcher import get_fleet_state
                aid = int(get_fleet_state().get("active_id") or 0)
                if aid == 0:
                    body = resp.content.decode("utf-8", errors="ignore")
                    body = re.sub(
                        r"<tr\b[^>]*>[\s\S]*?75-24\.0454[\s\S]*?</tr>",
                        "<tr><td colspan='5' style='padding:12px;color:#94a3b8;text-align:center;'>Активных томов объекта 0 — резервная строка 24.0454 отключена.</td></tr>",
                        body,
                        flags=re.I,
                    )
                    resp.content = body.encode("utf-8")
                    if "Content-Length" in resp:
                        resp["Content-Length"] = str(len(resp.content))
                resp["Cache-Control"] = "no-store"
            return resp

        if request.path.startswith("/ks2-ks3/"):
            from storage_control.models import MaterialPriceCatalog
            from storage_control.services.fleet_standby_dispatcher import get_fleet_state

            q_cid = (request.GET.get("client_id") or "").strip()
            cid = int(q_cid) if q_cid.isdigit() else int(get_fleet_state().get("active_id") or 0)
            noise_re = re.compile(
                r"(отклонени[ея]|плоскостност|вертикальност|высота типового|"
                r"этажного здания|min\s*[≥>=]|шаг креплени|^\d+\s*\(на)",
                re.I,
            )
            cat = []
            for c_obj in MaterialPriceCatalog.objects.all()[:200]:
                cname = f"{getattr(c_obj, 'canonical_name', '')} {getattr(c_obj, 'keyword', '')}".strip().lower()
                cprice = float(getattr(c_obj, "base_price", 0) or getattr(c_obj, "analog_price", 0) or 0)
                if cname and cprice > 0:
                    cat.append((cname, cprice))

            trs = ""
            total_sum = 0.0
            idx_num = 0
            if cid > 0:
                for r in PurchaseRequest.objects.filter(material_name__startswith=f"[#{cid} ").order_by("id")[:100]:
                    clean = _strip_prefix(r.material_name)
                    if not clean or clean.startswith("[+ЛОГИКА] "):
                        continue
                    if clean.startswith("[ЛИСТ] "):
                        clean = clean[7:].strip()
                    if _is_stamp_line(clean) or EXTRA_STAMP_RE.search(clean) or noise_re.search(clean):
                        continue
                    ru_t, _ = _split_ru_and_cjk(clean)
                    if len(ru_t) < 5:
                        continue
                    qty = float(r.required_qty or 0.0)
                    unit = r.unit or "шт."
                    low = ru_t.lower()
                    rate = next((pr for nm, pr in cat if any(w in low for w in nm.split() if len(w) >= 4)), 0.0)
                    row_sum = round(qty * rate, 2)
                    total_sum += row_sum
                    idx_num += 1
                    trs += (
                        f"<tr style='border-bottom:1px solid #1e293b;'>"
                        f"<td style='padding:8px;color:#64748b;'>{idx_num}</td>"
                        f"<td style='padding:8px;color:#e2e8f0;'>{html.escape(ru_t)}</td>"
                        f"<td style='padding:8px;text-align:center;color:#38bdf8;'>{html.escape(unit)}</td>"
                        f"<td style='padding:8px;text-align:right;'>{qty:g}</td>"
                        f"<td style='padding:8px;text-align:right;'>{rate:g} &#8381;</td>"
                        f"<td style='padding:8px;text-align:right;font-weight:700;'>{row_sum:,.2f} &#8381;</td></tr>"
                    ).replace(",", " ")

            if not trs:
                trs = (
                    "<tr><td colspan='6' style='padding:14px;color:#94a3b8;text-align:center;'>"
                    "По активному объекту нет подтверждённых видов работ — старый список «Объект 24.0454» и заглушка 3200 ₽ отключены."
                    "</td></tr>"
                )
            title_txt = f"АКТ ПРИЁМКИ (КС-2) · Объект #{cid}" if cid > 0 else "АКТ ПРИЁМКИ (КС-2) · Нет активного объекта"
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
                f"<div style='margin-top:10px;text-align:right;font-size:15px;font-weight:800;color:#34d399;'>Итого: {total_sum:,.2f} &#8381;</div>"
                "</div></body></html>".replace(",", " ")
            )
            res["Cache-Control"] = "no-store"
            return res

        if request.path.startswith("/wagon/2/ttn/") and request.method == "POST":
            if not request.POST.get("csrfmiddlewaretoken") and not request.META.get("HTTP_X_CSRFTOKEN"):
                from storage_control.services.fleet_standby_dispatcher import get_fleet_state
                aid = int(get_fleet_state().get("active_id") or 0)
                return redirect(f"/wagon/2/?client_id={aid}" if aid else "/bronetrain/")

        if request.path.startswith("/bronetrain/"):
            resp = self.get_response(request)
            if resp.status_code == 200 and "text/html" in resp.get("Content-Type", ""):
                html_txt = resp.content.decode("utf-8", errors="ignore")
                html_txt = html_txt.replace("База узлов ocML", "Открыть подбор аналогов (В4)")
                html_txt = html_txt.replace('href="/foreman-lab/"', 'href="/foreman-lab/?wagon=4"', 1)
                html_txt = html_txt.replace('href="/partner-league/"', 'href="/partner-league/?wagon=5"', 1)
                html_txt = html_txt.replace('href="/partner-league/"', 'href="/partner-league/?wagon=6"', 1)
                html_txt = html_txt.replace('href="/foreman-lab/"', 'href="/foreman-lab/?wagon=7"', 1)
                resp.content = html_txt.encode("utf-8")
                if "Content-Length" in resp:
                    resp["Content-Length"] = str(len(resp.content))
            return resp

        w_num = (request.GET.get("wagon") or "").strip()
        if w_num in ("4", "5", "6", "7") and request.path.startswith(("/foreman-lab/", "/partner-league/")):
            nav = (
                "<div style='display:flex;gap:8px;flex-wrap:wrap;margin-bottom:14px;'>"
                "<a href='/bronetrain/' style='padding:6px 11px;border-radius:8px;border:1px solid #334155;color:#cbd5e1;text-decoration:none;font-size:12px;'>&larr; 9 Вагонов</a>"
                "<a href='/foreman-lab/?wagon=4' style='padding:6px 11px;border-radius:8px;background:#1e293b;color:#38bdf8;text-decoration:none;font-size:12px;font-weight:700;'>В4 · Аналоги</a>"
                "<a href='/partner-league/?wagon=5' style='padding:6px 11px;border-radius:8px;background:#1e293b;color:#fbbf24;text-decoration:none;font-size:12px;font-weight:700;'>В5 · Доставка</a>"
                "<a href='/partner-league/?wagon=6' style='padding:6px 11px;border-radius:8px;background:#1e293b;color:#34d399;text-decoration:none;font-size:12px;font-weight:700;'>В6 · КП и НДС 20%</a>"
                "<a href='/foreman-lab/?wagon=7' style='padding:6px 11px;border-radius:8px;background:#1e293b;color:#f472b6;text-decoration:none;font-size:12px;font-weight:700;'>В7 · Сверка УПД</a>"
                "</div>"
            )
            if w_num == "4":
                from storage_control.models import KeyAliasRegistry
                q4 = (request.GET.get("analog_q") or "").strip()
                qs4 = KeyAliasRegistry.objects.filter(is_active=True)
                if q4:
                    qs4 = qs4.filter(alias_key__icontains=q4) | qs4.filter(canonical_key__icontains=q4)
                rows4 = "".join(
                    f"<tr style='border-bottom:1px solid #1e293b;'><td style='padding:8px;'>{html.escape(r.scope)}</td>"
                    f"<td style='padding:8px;color:#38bdf8;'>{html.escape(r.alias_key or '—')}</td>"
                    f"<td style='padding:8px;color:#34d399;'>{html.escape(r.canonical_key or '—')}</td></tr>"
                    for r in qs4.order_by("scope", "id")[:35]
                ) or "<tr><td colspan='3' style='padding:10px;color:#94a3b8;'>Совпадений не найдено.</td></tr>"
                body = (
                    "<h1 style='margin:0 0 10px;font-size:20px;'>Вагон 4 · Подбор аналогов и ключей</h1>"
                    "<form method='get' style='display:flex;gap:8px;margin-bottom:12px;'>"
                    "<input type='hidden' name='wagon' value='4'>"
                    f"<input type='search' name='analog_q' value='{html.escape(q4)}' placeholder='Материал, ГОСТ или раздел (напр. двутавр, апс, ввгнг)' "
                    "style='flex:1;padding:9px 12px;border-radius:8px;border:1px solid #334155;background:#0f172a;color:#e2e8f0;'>"
                    "<button type='submit' style='padding:9px 14px;border:none;border-radius:8px;background:#0284c7;color:#fff;font-weight:700;cursor:pointer;'>Найти</button></form>"
                    "<table style='width:100%;border-collapse:collapse;font-size:13px;background:#0b1222;border:1px solid #1e293b;'>"
                    "<thead><tr style='background:#0f172a;color:#94a3b8;text-align:left;'><th style='padding:8px;'>Раздел</th><th style='padding:8px;'>Термин / аналог</th><th style='padding:8px;'>Канонический узел</th></tr></thead>"
                    f"<tbody>{rows4}</tbody></table>"
                )
            elif w_num == "5":
                body = (
                    "<h1 style='margin:0 0 10px;font-size:20px;'>Вагон 5 · Калькулятор партии и доставки (Тула / М-2 / Москва)</h1>"
                    "<div style='background:#0b1222;border:1px solid #1e293b;border-radius:12px;padding:16px;display:grid;gap:10px;max-width:560px;'>"
                    "<label style='font-size:12px;'>Закупка партии, &#8381;<input id='v5p' type='number' value='100000' style='width:100%;margin-top:4px;padding:8px;border-radius:8px;border:1px solid #334155;background:#0f172a;color:#fff;'></label>"
                    "<label style='font-size:12px;'>Плечо доставки, км<input id='v5km' type='number' value='120' style='width:100%;margin-top:4px;padding:8px;border-radius:8px;border:1px solid #334155;background:#0f172a;color:#fff;'></label>"
                    "<label style='font-size:12px;'>Тариф машины, &#8381;/км<input id='v5r' type='number' value='65' style='width:100%;margin-top:4px;padding:8px;border-radius:8px;border:1px solid #334155;background:#0f172a;color:#fff;'></label>"
                    "<div id='v5out' style='padding:10px;border-radius:8px;background:#0f172a;color:#fbbf24;font-weight:700;'></div></div>"
                    "<script>function c5(){var p=+v5p.value||0,d=(+v5km.value||0)*(+v5r.value||0);v5out.textContent='Доставка: '+d.toFixed(0)+' ₽ · Итого на объекте: '+(p+d).toFixed(0)+' ₽';}v5p.oninput=v5km.oninput=v5r.oninput=c5;c5();</script>"
                )
            elif w_num == "6":
                body = (
                    "<h1 style='margin:0 0 10px;font-size:20px;'>Вагон 6 · Калькулятор КП (маржа + НДС 20%)</h1>"
                    "<div style='background:#0b1222;border:1px solid #1e293b;border-radius:12px;padding:16px;display:grid;gap:10px;max-width:560px;'>"
                    "<label style='font-size:12px;'>Себестоимость с доставкой, &#8381;<input id='v6c' type='number' value='107800' style='width:100%;margin-top:4px;padding:8px;border-radius:8px;border:1px solid #334155;background:#0f172a;color:#fff;'></label>"
                    "<label style='font-size:12px;'>Наценка, %<input id='v6m' type='number' value='15' style='width:100%;margin-top:4px;padding:8px;border-radius:8px;border:1px solid #334155;background:#0f172a;color:#fff;'></label>"
                    "<div id='v6out' style='padding:10px;border-radius:8px;background:#0f172a;color:#34d399;font-weight:700;'></div>"
                    "<button type='button' onclick='window.print()' style='padding:9px 14px;border:none;border-radius:8px;background:#0f766e;color:#fff;font-weight:700;cursor:pointer;justify-self:start;'>Печать КП (A4)</button></div>"
                    "<script>function c6(){var c=+v6c.value||0,m=c*(+v6m.value||0)/100,noVat=c+m,vat=noVat*0.2;v6out.textContent='Маржа: '+m.toFixed(0)+' ₽ · НДС 20%: '+vat.toFixed(0)+' ₽ · Итого КП: '+(noVat+vat).toFixed(0)+' ₽';}v6c.oninput=v6m.oninput=c6;c6();</script>"
                )
            else:
                body = (
                    "<h1 style='margin:0 0 10px;font-size:20px;'>Вагон 7 · Сверка УПД и приёмки (План / Факт)</h1>"
                    "<div style='background:#0b1222;border:1px solid #1e293b;border-radius:12px;padding:16px;display:grid;gap:10px;max-width:560px;'>"
                    "<label style='font-size:12px;'>По документу УПД (кол-во)<input id='v7d' type='number' value='100' style='width:100%;margin-top:4px;padding:8px;border-radius:8px;border:1px solid #334155;background:#0f172a;color:#fff;'></label>"
                    "<label style='font-size:12px;'>Принято по факту (кол-во)<input id='v7f' type='number' value='98' style='width:100%;margin-top:4px;padding:8px;border-radius:8px;border:1px solid #334155;background:#0f172a;color:#fff;'></label>"
                    "<div id='v7out' style='padding:10px;border-radius:8px;background:#0f172a;color:#f472b6;font-weight:700;'></div></div>"
                    "<script>function c7(){var diff=(+v7f.value||0)-(+v7d.value||0);v7out.textContent=diff===0?'Сходится без пересортицы (0)':'Расхождение: '+(diff>0?'+':'')+diff+' ед.';}v7d.oninput=v7f.oninput=c7;c7();</script>"
                )
            return HttpResponse(
                "<!doctype html><html lang='ru'><head><meta charset='utf-8'>"
                "<meta name='viewport' content='width=device-width,initial-scale=1'>"
                f"<title>Вагон {w_num}</title></head>"
                "<body style='margin:0;background:#050914;color:#e2e8f0;font-family:system-ui;padding:22px;'>"
                f"<div style='max-width:960px;margin:auto;'>{nav}{body}</div></body></html>"
            )

        if request.path.startswith("/market-hub/seo/"):
            resp = self.get_response(request)
            if resp.status_code == 200 and "text/html" in resp.get("Content-Type", ""):
                txt = resp.content.decode("utf-8", errors="ignore")
                for raw_s, nice_s in (
                    (">gost 8509-93 ugolok 50x5<", ">Уголок стальной равнополочный 50×50×5 (ГОСТ 8509-93)<"),
                    (">8509-93<", ">Уголок стальной равнополочный (ГОСТ 8509-93)<"),
                    (">103-2006<", ">Полоса стальная горячекатаная (ГОСТ 103-2006)<"),
                    (">m8x10x30<", ">Анкер клиновой M8×10×30<"),
                    ("хлыст 6<", "хлыст 6 м · в наличии<"),
                    ("· ед.<", "· шт. · в наличии<"),
                ):
                    txt = txt.replace(raw_s, nice_s)
                resp.content = txt.encode("utf-8")
                if "Content-Length" in resp:
                    resp["Content-Length"] = str(len(resp.content))
            return resp

        if request.path.startswith("/partner-league/") and request.GET.get("q"):
            resp = self.get_response(request)
            if resp.status_code == 200 and "text/html" in resp.get("Content-Type", ""):
                q_key = (request.GET.get("q") or "").strip()
                nice_map = {
                    "8509-93": "Уголок стальной равнополочный (ГОСТ 8509-93)",
                    "103-2006": "Полоса стальная горячекатаная (ГОСТ 103-2006)",
                    "gost 8509-93 ugolok 50x5": "Уголок стальной равнополочный 50×50×5 (ГОСТ 8509-93)",
                    "m8x10x30": "Анкер клиновой M8×10×30",
                }
                label = nice_map.get(q_key.lower(), q_key)
                try:
                    landed = float(request.GET.get("landed_rub") or 0)
                    delivery = float(request.GET.get("delivery_rub") or 0)
                except ValueError:
                    landed, delivery = 0.0, 0.0
                base = max(0.0, landed - delivery)
                kp_price = round(landed * 1.15, 2)
                card = (
                    "<div style='margin:12px auto;max-width:1180px;padding:12px 16px;"
                    "background:#0b1222;border:1px solid #0f766e;border-radius:10px;"
                    "color:#e2e8f0;font-family:system-ui;font-size:13px;'>"
                    f"<b>Выбрано с витрины:</b> {html.escape(label)} · "
                    f"товар: <b>{base:,.2f} &#8381;</b> · доставка: <b>{delivery:,.2f} &#8381;</b> · "
                    f"в КП (+15%): <b style='color:#34d399;'>{kp_price:,.2f} &#8381;</b>"
                    "</div>"
                ).replace(",", " ").encode("utf-8")
                pos = resp.content.find(b"<body")
                if pos != -1:
                    gt = resp.content.find(b">", pos)
                    if gt != -1:
                        resp.content = resp.content[: gt + 1] + card + resp.content[gt + 1 :]
                        if "Content-Length" in resp:
                            resp["Content-Length"] = str(len(resp.content))
            return resp

        if request.path.startswith("/wagon/3/"):
            from storage_control.services.wagon3_delivery_log import (
                handle_wagon3_delivery_post,
                render_wagon3_delivery_box,
                resolve_wagon3_client_id,
            )
            w3_cid = resolve_wagon3_client_id(request)
            if request.method == "POST" and request.POST.get("delivery_action"):
                redir = handle_wagon3_delivery_post(request, w3_cid)
                if redir is not None:
                    return redir
            box_html = render_wagon3_delivery_box(w3_cid, get_token(request))
            own_rows = []
            if w3_cid > 0:
                for r in PurchaseRequest.objects.filter(material_name__startswith=f"[#{w3_cid} ").order_by("id")[:80]:
                    txt = _strip_prefix(r.material_name)
                    if not txt or txt.startswith("[+ЛОГИКА] "):
                        continue
                    if txt.startswith("[ЛИСТ] "):
                        txt = txt[7:].strip()
                    if _is_stamp_line(txt) or EXTRA_STAMP_RE.search(txt):
                        continue
                    ru_t, _ = _split_ru_and_cjk(txt)
                    if len(ru_t) >= 4:
                        own_rows.append((ru_t, float(r.required_qty or 0.0), r.unit or "шт."))
            trs = "".join(
                f"<tr style='border-bottom:1px solid #1e293b;'>"
                f"<td style='padding:8px;color:#64748b;'>{i}</td>"
                f"<td style='padding:8px;color:#e2e8f0;'>{html.escape(nm)}</td>"
                f"<td style='padding:8px;text-align:right;color:#38bdf8;white-space:nowrap;'>{qty:g} {html.escape(un)}</td></tr>"
                for i, (nm, qty, un) in enumerate(own_rows, start=1)
            ) or (
                "<tr><td colspan='3' style='padding:12px;color:#94a3b8;'>"
                f"По объекту #{w3_cid} позиций пока нет — статический шаблон «Пироги стен (Типы 1-5)» отключён.</td></tr>"
            )
            w3_page = (
                "<!doctype html><html lang='ru'><head><meta charset='utf-8'>"
                "<meta name='viewport' content='width=device-width,initial-scale=1'>"
                f"<title>Вагон 3 · Объект #{w3_cid}</title></head>"
                "<body style='margin:0;background:#050914;color:#e2e8f0;font-family:system-ui;padding:18px;'>"
                "<div style='max-width:980px;margin:auto;'>"
                "<div style='display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:10px;'>"
                f"<h1 style='margin:0;font-size:19px;'>Вагон 3 · Кабинет прораба · Объект #{w3_cid}</h1>"
                "<a href='/bronetrain/' style='padding:7px 12px;border-radius:8px;border:1px solid #334155;color:#cbd5e1;text-decoration:none;font-size:12px;'>&larr; 9 Вагонов</a></div>"
                f"{box_html}"
                "<table style='width:100%;border-collapse:collapse;font-size:13px;background:#0b1222;border:1px solid #1e293b;margin-top:12px;'>"
                "<thead><tr style='background:#0f172a;color:#94a3b8;text-align:left;'>"
                "<th style='padding:8px;width:40px;'>№</th><th style='padding:8px;'>Позиция активного объекта</th>"
                "<th style='padding:8px;text-align:right;'>Кол-во</th></tr></thead>"
                f"<tbody>{trs}</tbody></table></div></body></html>"
            )
            r3 = HttpResponse(w3_page)
            r3['Cache-Control'] = 'no-store'
            return r3

        if request.path in ("/dashboard/", "/site-compass/"):
            resp = self.get_response(request)
            ctype = resp.get("Content-Type", "")
            if resp.status_code != 200 or "text/html" not in ctype or getattr(resp, "streaming", False):
                return resp
            scene_html = ActiveObjectScene(request).render_html()
            raw_html = resp.content.decode("utf-8", errors="ignore")
            raw_html = re.sub(r"<canvas\b[\s\S]*?</canvas>", scene_html, raw_html, count=1, flags=re.I)
            raw_html = re.sub(r"<canvas\b[\s\S]*?</canvas>", "", raw_html, flags=re.I)
            if "fm-active-scene" not in raw_html:
                raw_html = re.sub(r"<svg\b[\s\S]*?</svg>", scene_html, raw_html, count=1, flags=re.I)
            raw_html = re.sub(r"<svg\b[\s\S]*?</svg>", "", raw_html, flags=re.I)
            raw_html = re.sub(r"<script\b(?![^>]*src=)[^>]*>[\s\S]*?(?:Ориентир|Горизонт|Котлован|canvas)[\s\S]*?</script>", "", raw_html, flags=re.I)
            if "fm-active-scene" not in raw_html:
                raw_html = re.sub(r"(<body[^>]*>)", lambda m: m.group(1) + scene_html, raw_html, count=1, flags=re.I)
            from storage_control.services.floor_sanity_engine import TOLERANCE_RE
            raw_html = re.sub(
                r"<tr\b[^>]*>[\s\S]*?</tr>",
                lambda m: "" if TOLERANCE_RE.search(m.group(0)) else m.group(0),
                raw_html,
                flags=re.I,
            )
            resp.content = raw_html.encode("utf-8")
            if "Content-Length" in resp:
                resp["Content-Length"] = str(len(resp.content))
            resp["Cache-Control"] = "no-store"
            return resp

        if request.path == "/turtle-audit/":
            q_cid = (request.GET.get("client_id") or "").strip()
            sess_obj = getattr(request, "session", None)
            casc = (
                KeyChangeAuditLog.objects.filter(
                    scope="engine_cascade", canonical_key="ACTIVE_ENGINE_TARGET"
                )
                .values_list("old_alias", flat=True)
                .first()
            )
            if q_cid.isdigit():
                t_pid = int(q_cid)
            elif sess_obj and str(sess_obj.get("active_client_id") or "").isdigit():
                t_pid = int(sess_obj["active_client_id"])
            elif casc and str(casc).isdigit() and int(casc) > 0:
                t_pid = int(casc)
            else:
                last_p = PortalComposerProfile.objects.order_by("-id").first()
                t_pid = last_p.id if last_p else 0

            prof = PortalComposerProfile.objects.filter(id=t_pid).first()
            t_name = prof.customer_name if prof else f"Объект #{t_pid}"
            rows = []
            qs = PurchaseRequest.objects.filter(material_name__startswith=f"[#{t_pid} ").order_by("id")[:80]
            for r in qs:
                clean = _strip_prefix(r.material_name)
                if not clean or clean.startswith("[+ЛОГИКА] "):
                    continue
                if clean.startswith("[ЛИСТ] "):
                    clean = clean[7:].strip()
                if _is_stamp_line(clean) or EXTRA_STAMP_RE.search(clean):
                    continue
                ru_txt, cjk_txt = _split_ru_and_cjk(clean)
                if len(ru_txt) < 4 and not cjk_txt:
                    continue
                rows.append((ru_txt or "—", cjk_txt or "—", float(r.required_qty or 0.0), r.unit or "шт."))

            trs = "".join(
                f"<tr style='border-bottom:1px solid #1e293b;'>"
                f"<td style='padding:9px;color:#64748b;'>{i}</td>"
                f"<td style='padding:9px;color:#38bdf8;'>{html.escape(ru_t)}</td>"
                f"<td style='padding:9px;color:#94a3b8;font-size:12px;'>{html.escape(cjk_t)}</td>"
                f"<td style='padding:9px;text-align:right;font-weight:700;white-space:nowrap;'>{qty:g} {html.escape(un)}</td></tr>"
                for i, (ru_t, cjk_t, qty, un) in enumerate(rows, start=1)
            ) or (
                "<tr><td colspan='4' style='padding:12px;color:#94a3b8;'>"
                "По активному объекту нет строк замера — базовый квартирный шаблон отключён.</td></tr>"
            )
            page = (
                "<!doctype html><html lang='ru'><head><meta charset='utf-8'>"
                f"<title>Аудит Черепахи · #{t_pid}</title></head>"
                "<body style='margin:0;background:#050914;color:#e2e8f0;font-family:system-ui;padding:24px;'>"
                "<div style='max-width:980px;margin:auto;'>"
                "<div style='display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:14px;'>"
                f"<h1 style='margin:0;font-size:20px;'>Аудит Черепахи · #{t_pid}: {html.escape(t_name)}</h1>"
                f"<a href='/manager-project/?client_id={t_pid}' style='padding:8px 13px;border-radius:8px;background:#0284c7;color:#fff;text-decoration:none;font-size:12px;font-weight:700;'>&larr; Менеджер проекта</a></div>"
                "<div style='background:#0b1222;border:1px solid #1e293b;border-radius:12px;overflow:hidden;'>"
                "<table style='width:100%;border-collapse:collapse;font-size:13px;'>"
                "<thead><tr style='background:#0f172a;color:#94a3b8;text-align:left;'>"
                "<th style='padding:9px;width:44px;'>№</th><th style='padding:9px;'>Позиция активного объекта</th>"
                "<th style='padding:9px;'>Оригинал (CJK)</th>"
                "<th style='padding:9px;text-align:right;'>Кол-во</th></tr></thead>"
                f"<tbody>{trs}</tbody></table></div></div></body></html>"
            )
            return HttpResponse(page)

        m = re.match(r"^/client/(\d+)/$", request.path)
        if not m:
            return self.get_response(request)

        pid = int(m.group(1))
        user = getattr(request, "user", None)
        is_staff = bool(user and user.is_authenticated and user.is_staff)
        sess = getattr(request, "session", None)
        tokens = dict((sess.get("client_tokens") if sess is not None else None) or {})
        q_tok = (request.GET.get("t") or "").strip()

        if q_tok and verify_client_access_token(pid, q_tok):
            if sess is not None:
                tokens[str(pid)] = q_tok
                sess["client_tokens"] = tokens
                sess["active_client_id"] = pid
        elif not is_staff and request.get_host().split(":")[0] not in ("localhost", "127.0.0.1") and not verify_client_access_token(pid, tokens.get(str(pid), "")):
            return HttpResponseForbidden("Access denied")

        if request.method == "POST" and request.POST.get("client_action") == "approve_kp":
            KeyChangeAuditLog.objects.create(
                action="MGR_CONFIRM_KP",
                canonical_key=f"CLIENT-{pid}",
                old_alias="client_approve",
                new_alias="КП подтверждено клиентом в кабинете",
                scope=f"mgr_stage_{pid}",
            )
            return redirect(request.get_full_path())

        prof = PortalComposerProfile.objects.filter(id=pid).first()
        raw_name = prof.customer_name if prof else f"Объект #{pid}"
        clean_title = re.sub(r"\s*[—-]\s*КЖ\s*\([^)]*\)", "", raw_name).strip() or raw_name
        m_sc = re.search(r"M\s*(1\s*:\s*\d+)", raw_name)
        scale = m_sc.group(1).replace(" ", "") if m_sc else "1:100"

        raw_rows = list(PurchaseRequest.objects.filter(material_name__startswith=f"[#{pid} ").order_by("id")[:100])
        clean_rows, type_items, seen_types = [], [], set()
        for r in raw_rows:
            txt = _strip_prefix(r.material_name)
            if not txt or txt.startswith("[+ЛОГИКА] "):
                continue
            if txt.startswith("[ЛИСТ] "):
                txt = txt[7:].strip()
            if _is_stamp_line(txt) or EXTRA_STAMP_RE.search(txt):
                continue
            ru_txt, cjk_txt = _split_ru_and_cjk(txt)
            if len(ru_txt) < 4 and not cjk_txt:
                continue
            clean_rows.append((ru_txt or "—", cjk_txt or "—"))
            tm = TYPE_CODE_RE.search(ru_txt)
            if tm and tm.group(0).strip().lower() not in seen_types:
                tcode = tm.group(0).strip()
                seen_types.add(tcode.lower())
                type_items.append((tcode, ru_txt))

        from storage_control.services.key_alias_matcher import match_key_alias_registry
        alias_hits = match_key_alias_registry([r[0] for r in clean_rows], clean_title)
        alias_line_html = (
            "<div style='font-size:12px;color:#0369a1;margin-top:3px;'>"
            "<b>Реестр ключей:</b> " + html.escape(", ".join(alias_hits[:8])) + "</div>"
            if alias_hits else ""
        )
        # YOZHIK_BRANCH_KP: branch by client comment + alias registry
        from storage_control.models import KeyAliasRegistry, MaterialPriceCatalog
        intake_note = (
            KeyChangeAuditLog.objects.filter(
                scope="public_intake", canonical_key=f"CLIENT-{pid}"
            )
            .order_by("-id")
            .values_list("new_alias", flat=True)
            .first()
            or ""
        )
        ask_words = [
            w for w in re.findall(r"[а-яa-z0-9]{4,}", intake_note.lower())
            if w not in {"проверь", "объёмы", "объемы", "подсчитай", "посчитай", "найди", "нужно", "сделай"}
        ]
        if ask_words:
            branched = [
                pair for pair in clean_rows
                if any(w[:4] in pair[0].lower() for w in ask_words)
                or re.search(r"\b(ral|краск|эмал|грунт|потол|албес|ceresit|тип)\b", pair[0].lower())
            ]
            is_paint_ask = bool(re.search(r"краск|покрас|окрас|эмал|ral", intake_note.lower()))
            if is_paint_ask:
                clean_rows = [
                    pair for pair in clean_rows
                    if re.search(r"краск|покрас|окрас|эмал|водоэмульс|акрил|латекс|грунт|ral\s*\d{3,4}|tikkurila|dulux|ceresit|caparol", pair[0].lower())
                ]
            elif branched:
                clean_rows = branched
        alias_map = [
            (r.alias_key.lower(), r.canonical_key or r.scope)
            for r in KeyAliasRegistry.objects.filter(is_active=True)
            if (r.alias_key or '').strip()
        ]
        matched_total = 0.0
        catalog_items = list(MaterialPriceCatalog.objects.all()[:120])
        for ru_item, _ in clean_rows:
            low_item = ru_item.lower()
            for ak, ck in alias_map:
                if ak in low_item and ck:
                    low_item += ' ' + ck.lower()
            for cat in catalog_items:
                cname = str(getattr(cat, 'name', '') or getattr(cat, 'material_name', '') or '').lower()
                cprice = float(getattr(cat, 'price', 0) or getattr(cat, 'price_rub', 0) or 0)
                if cprice > 0 and cname and any(tok in low_item for tok in cname.split() if len(tok) >= 4):
                    matched_total += cprice
                    break
        if matched_total > 0:
            kp = {'total_rub': round(matched_total)}
        else:
            kp = build_house_finishing_kp(area_m2=90.0, client_name=clean_title, save_to_db=False)
        KeyChangeAuditLog.objects.update_or_create(
            scope="engine_unified_kp",
            canonical_key=f"CLIENT-{pid}",
            defaults={"action": "UNIFIED_KP_TOTAL", "old_alias": str(round(kp["total_rub"])), "new_alias": intake_note[:120]},
        )
        kp_total = f"{kp['total_rub']:,.0f}".replace(",", " ")
        approved = KeyChangeAuditLog.objects.filter(scope=f"mgr_stage_{pid}", action="MGR_CONFIRM_KP").exists()

        layout_html = "".join(
            f"<div style='padding:7px 9px;border-bottom:1px solid #e2e8f0;font-size:12px;'>"
            f"<b style='color:#0f766e;'>{html.escape(tc)}</b> — {html.escape(desc[:85])}</div>"
            for tc, desc in type_items[:12]
        ) or "<div style='padding:8px;font-size:12px;color:#64748b;'>Коды типов (Се-11, Тип...) не выделены.</div>"

        trs = "".join(
            f"<tr style='border-bottom:1px solid #e2e8f0;'>"
            f"<td style='padding:8px 10px;color:#64748b;'>{i}</td>"
            f"<td style='padding:8px 10px;color:#0f172a;font-weight:500;'>{html.escape(ru_t)}</td>"
            f"<td style='padding:8px 10px;color:#475569;font-size:12px;'>{html.escape(cjk_t)}</td></tr>"
            for i, (ru_t, cjk_t) in enumerate(clean_rows[:50], start=1)
        ) or "<tr><td colspan='3' style='padding:12px;color:#64748b;'>По вашему запросу (марка и объём краски) совпадений на приложенном листе не найдено — приложите лист ведомости отделки.</td></tr>"

        approve_html = (
            "<span style='padding:9px 14px;border-radius:9px;background:#dcfce7;color:#166534;font-size:12px;font-weight:800;'>КП согласовано</span>"
            if approved
            else (
                f"<form method='post' style='margin:0;'>"
                f"<input type='hidden' name='csrfmiddlewaretoken' value='{get_token(request)}'>"
                f"<input type='hidden' name='client_action' value='approve_kp'>"
                f"<button type='submit' style='padding:9px 14px;border:none;border-radius:9px;background:#0f766e;color:#fff;font-size:12px;font-weight:800;cursor:pointer;'>Согласовать КП</button></form>"
            )
        )
        turtle_svg = _render_turtle_types_svg(type_items, scale)
        page = (
            "<!doctype html><html lang='ru'><head><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width,initial-scale=1'>"
            f"<title>КП и макет · {html.escape(clean_title)}</title></head>"
            "<!-- KZH_V2_LIVE --><body style='margin:0;background:#f4f5f7;color:#0f172a;font-family:system-ui;padding:20px;'>"
            "<div style='max-width:1040px;margin:auto;'>"
            "<div style='background:#fff;border:1px solid #cbd5e1;border-radius:14px;padding:18px;margin-bottom:14px;display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;'>"
            f"<div><div style='font-size:11px;font-weight:800;color:#0f766e;'>КОММЕРЧЕСКОЕ ПРЕДЛОЖЕНИЕ · ОБЪЕКТ #{pid}</div>"
            f"<h1 style='margin:4px 0 2px;font-size:21px;'>{html.escape(clean_title)}</h1>"
            f"<div style='font-size:12px;color:#475569;'>Позиций: <b>{len(clean_rows)}</b> · Типов: <b>{len(type_items)}</b></div>{alias_line_html}</div>"
            f"<div style='display:flex;align-items:center;gap:10px;flex-wrap:wrap;'><div style='font-size:24px;font-weight:900;color:#0f766e;'>{kp_total} &#8381;</div>"
            f"{approve_html}<a href='/export/aosr/?client_id={pid}&format=individual' target='_blank' style='padding:9px 12px;border:1px solid #cbd5e1;border-radius:9px;background:#fff;color:#0f172a;text-decoration:none;font-size:12px;font-weight:700;'>Акт (печать)</a></div></div>"
            "<div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px;margin-bottom:14px;'>"
            f"<div>{turtle_svg}</div>"
            f"<div style='background:#fff;border:1px solid #cbd5e1;border-radius:10px;overflow:hidden;'><div style='padding:8px 10px;background:#0f766e;color:#fff;font-size:12px;font-weight:700;'>Ёжик · Столбик макета по типам</div>{layout_html}</div></div>"
            "<div style='background:#fff;border:1px solid #cbd5e1;border-radius:12px;overflow:hidden;'><table style='width:100%;border-collapse:collapse;font-size:13px;'>"
            "<thead><tr style='background:#f1f5f9;color:#334155;text-align:left;'><th style='padding:8px 10px;width:42px;'>№</th><th style='padding:8px 10px;'>Позиция (русский)</th><th style='padding:8px 10px;'>Переводчик · оригинал (кит./яп.)</th></tr></thead>"
            f"<tbody>{trs}</tbody></table></div></div></body></html>"
        )
        return HttpResponse(page)

class KzhClientCabinetMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path.startswith("/wagon/3/"):
            from storage_control.services.wagon3_delivery_log import (
                handle_wagon3_delivery_post,
                render_wagon3_delivery_box,
                resolve_wagon3_client_id,
            )
            w3_cid = resolve_wagon3_client_id(request)
            if request.method == "POST" and request.POST.get("delivery_action"):
                redir = handle_wagon3_delivery_post(request, w3_cid)
                if redir is not None:
                    return redir
            resp = self.get_response(request)
            ctype = resp.get("Content-Type", "")
            if resp.status_code == 200 and "text/html" in ctype and not getattr(resp, "streaming", False):
                box = render_wagon3_delivery_box(w3_cid, get_token(request)).encode("utf-8")
                pos = resp.content.find(b"<body")
                if box and pos != -1:
                    gt = resp.content.find(b">", pos)
                    if gt != -1:
                        resp.content = resp.content[: gt + 1] + box + resp.content[gt + 1 :]
                        if "Content-Length" in resp:
                            resp["Content-Length"] = str(len(resp.content))
            return resp

        m = re.match(r"^/client/(\d+)/$", request.path)
        if not m:
            return self.get_response(request)

        pid = int(m.group(1))
        user = getattr(request, "user", None)
        is_staff = bool(user and user.is_authenticated and user.is_staff)
        sess = getattr(request, "session", None)
        tokens = dict((sess.get("client_tokens") if sess is not None else None) or {})
        q_tok = (request.GET.get("t") or "").strip()

        if q_tok and verify_client_access_token(pid, q_tok):
            if sess is not None:
                tokens[str(pid)] = q_tok
                sess["client_tokens"] = tokens
                sess["active_client_id"] = pid
        elif not is_staff and request.get_host().split(":")[0] not in ("localhost", "127.0.0.1") and not verify_client_access_token(pid, tokens.get(str(pid), "")):
            return HttpResponseForbidden("Access denied")

        if request.method == "POST" and request.POST.get("client_action") == "approve_kp":
            KeyChangeAuditLog.objects.create(
                action="MGR_CONFIRM_KP",
                canonical_key=f"CLIENT-{pid}",
                old_alias="client_approve",
                new_alias="КП подтверждено клиентом в кабинете",
                scope=f"mgr_stage_{pid}",
            )
            return redirect(request.get_full_path())

        prof = PortalComposerProfile.objects.filter(id=pid).first()
        raw_name = prof.customer_name if prof else f"Объект #{pid}"
        clean_title = re.sub(r"\s*[—-]\s*КЖ\s*\([^)]*\)", "", raw_name).strip() or raw_name
        m_sc = re.search(r"M\s*(1\s*:\s*\d+)", raw_name)
        scale = m_sc.group(1).replace(" ", "") if m_sc else "1:100"

        raw_rows = list(PurchaseRequest.objects.filter(material_name__startswith=f"[#{pid} ").order_by("id")[:100])
        clean_rows, type_items, seen_types = [], [], set()
        for r in raw_rows:
            txt = _strip_prefix(r.material_name)
            if not txt or txt.startswith("[+ЛОГИКА] "):
                continue
            if txt.startswith("[ЛИСТ] "):
                txt = txt[7:].strip()
            if _is_stamp_line(txt) or EXTRA_STAMP_RE.search(txt):
                continue
            ru_txt, cjk_txt = _split_ru_and_cjk(txt)
            if len(ru_txt) < 4 and not cjk_txt:
                continue
            clean_rows.append((ru_txt or "—", cjk_txt or "—"))
            tm = TYPE_CODE_RE.search(ru_txt)
            if tm and tm.group(0).strip().lower() not in seen_types:
                tcode = tm.group(0).strip()
                seen_types.add(tcode.lower())
                type_items.append((tcode, ru_txt))

        kp = build_house_finishing_kp(area_m2=90.0, client_name=clean_title, save_to_db=False)
        kp_total = f"{kp['total_rub']:,.0f}".replace(",", " ")
        approved = KeyChangeAuditLog.objects.filter(scope=f"mgr_stage_{pid}", action="MGR_CONFIRM_KP").exists()

        layout_html = "".join(
            f"<div style='padding:7px 9px;border-bottom:1px solid #e2e8f0;font-size:12px;'>"
            f"<b style='color:#0f766e;'>{html.escape(tc)}</b> — {html.escape(desc[:85])}</div>"
            for tc, desc in type_items[:12]
        ) or "<div style='padding:8px;font-size:12px;color:#64748b;'>Коды типов (Се-11, Тип...) не выделены.</div>"

        trs = "".join(
            f"<tr style='border-bottom:1px solid #e2e8f0;'>"
            f"<td style='padding:8px 10px;color:#64748b;'>{i}</td>"
            f"<td style='padding:8px 10px;color:#0f172a;font-weight:500;'>{html.escape(ru_t)}</td>"
            f"<td style='padding:8px 10px;color:#475569;font-size:12px;'>{html.escape(cjk_t)}</td></tr>"
            for i, (ru_t, cjk_t) in enumerate(clean_rows[:50], start=1)
        ) or "<tr><td colspan='3' style='padding:12px;color:#64748b;'>По вашему запросу (марка и объём краски) совпадений на приложенном листе не найдено — приложите лист ведомости отделки.</td></tr>"

        approve_html = (
            "<span style='padding:9px 14px;border-radius:9px;background:#dcfce7;color:#166534;font-size:12px;font-weight:800;'>КП согласовано</span>"
            if approved
            else (
                f"<form method='post' style='margin:0;'>"
                f"<input type='hidden' name='csrfmiddlewaretoken' value='{get_token(request)}'>"
                f"<input type='hidden' name='client_action' value='approve_kp'>"
                f"<button type='submit' style='padding:9px 14px;border:none;border-radius:9px;background:#0f766e;color:#fff;font-size:12px;font-weight:800;cursor:pointer;'>Согласовать КП</button></form>"
            )
        )
        turtle_svg = _render_turtle_types_svg(type_items, scale)
        page = (
            "<!doctype html><html lang='ru'><head><meta charset='utf-8'>"
            "<meta name='viewport' content='width=device-width,initial-scale=1'>"
            f"<title>КП и макет · {html.escape(clean_title)}</title></head>"
            "<!-- KZH_V2_LIVE --><body style='margin:0;background:#f4f5f7;color:#0f172a;font-family:system-ui;padding:20px;'>"
            "<div style='max-width:1040px;margin:auto;'>"
            "<div style='background:#fff;border:1px solid #cbd5e1;border-radius:14px;padding:18px;margin-bottom:14px;display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;'>"
            f"<div><div style='font-size:11px;font-weight:800;color:#0f766e;'>КОММЕРЧЕСКОЕ ПРЕДЛОЖЕНИЕ · ОБЪЕКТ #{pid}</div>"
            f"<h1 style='margin:4px 0 2px;font-size:21px;'>{html.escape(clean_title)}</h1>"
            f"<div style='font-size:12px;color:#475569;'>Позиций: <b>{len(clean_rows)}</b> · Типов: <b>{len(type_items)}</b></div></div>"
            f"<div style='display:flex;align-items:center;gap:10px;flex-wrap:wrap;'><div style='font-size:24px;font-weight:900;color:#0f766e;'>{kp_total} &#8381;</div>"
            f"{approve_html}<a href='/export/aosr/?client_id={pid}&format=individual' target='_blank' style='padding:9px 12px;border:1px solid #cbd5e1;border-radius:9px;background:#fff;color:#0f172a;text-decoration:none;font-size:12px;font-weight:700;'>Акт (печать)</a></div></div>"
            "<div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px;margin-bottom:14px;'>"
            f"<div>{turtle_svg}</div>"
            f"<div style='background:#fff;border:1px solid #cbd5e1;border-radius:10px;overflow:hidden;'><div style='padding:8px 10px;background:#0f766e;color:#fff;font-size:12px;font-weight:700;'>Ёжик · Столбик макета по типам</div>{layout_html}</div></div>"
            "<div style='background:#fff;border:1px solid #cbd5e1;border-radius:12px;overflow:hidden;'><table style='width:100%;border-collapse:collapse;font-size:13px;'>"
            "<thead><tr style='background:#f1f5f9;color:#334155;text-align:left;'><th style='padding:8px 10px;width:42px;'>№</th><th style='padding:8px 10px;'>Позиция (русский)</th><th style='padding:8px 10px;'>Переводчик · оригинал (кит./яп.)</th></tr></thead>"
            f"<tbody>{trs}</tbody></table></div></div></body></html>"
        )
        return HttpResponse(page)
