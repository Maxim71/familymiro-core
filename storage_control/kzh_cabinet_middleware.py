import asyncio
import re
from django.http import HttpResponse, HttpResponseForbidden
from storage_control.client_access_adaptive import verify_client_access_token
from storage_control.models import PortalComposerProfile, PurchaseRequest
from storage_control.services.live_pipeline_trace import (
    build_client_pipeline_trace,
    render_pipeline_trace_html,
)
from storage_control.services.zhuk_turtle_triton_bus import run_always_on_engine
from storage_control.site_issue_resolver import _is_stamp_line, _strip_prefix

class KzhClientCabinetMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path.startswith("/wagon/3/"):
            from django.middleware.csrf import get_token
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
        if request.path.startswith("/wagon/2/"):
            from storage_control.client_access_adaptive import make_client_access_token
            from storage_control.services.fleet_standby_dispatcher import get_fleet_state

            fleet = get_fleet_state()
            q_cid = (request.GET.get("client_id") or "").strip()
            if q_cid.isdigit():
                w_pid = int(q_cid)
            elif fleet["active_id"]:
                w_pid = int(fleet["active_id"])
            else:
                return HttpResponse(
                    "<!doctype html><html lang='ru'><head><meta charset='utf-8'><title>Вагон 2 · STANDBY</title></head>"
                    "<body style='margin:0;background:#050914;color:#e2e8f0;font-family:system-ui;padding:32px;'>"
                    "<div style='max-width:700px;margin:auto;background:#0b1222;border:1px solid #38bdf8;border-radius:16px;padding:22px;'>"
                    "<b>Вагон 2 в режиме ожидания (0 открытых объектов)</b> — чужие записи doc_id=82 и #5 скрыты."
                    "</div></body></html>"
                )

            prof = PortalComposerProfile.objects.filter(id=w_pid).first()
            w_name = prof.customer_name if prof else f"Объект #{w_pid}"
            own_rows = list(
                PurchaseRequest.objects.filter(material_name__startswith=f"[#{w_pid} ")
                .order_by("id")[:80]
            )
            trs = "".join(
                f"<tr style='border-bottom:1px solid #1e293b;'>"
                f"<td style='padding:9px;color:#64748b;'>{i}</td>"
                f"<td style='padding:9px;color:#e2e8f0;'>{_strip_prefix(r.material_name)}</td>"
                f"<td style='padding:9px;text-align:right;color:#38bdf8;white-space:nowrap;'>{float(r.required_qty or 0):g} {r.unit or 'шт.'}</td></tr>"
                for i, r in enumerate(own_rows, start=1)
            ) or (
                "<tr><td colspan='3' style='padding:12px;color:#94a3b8;'>"
                f"По объекту #{w_pid} строк пока нет — чужие записи из doc_id=82 отсечены.</td></tr>"
            )
            tok = make_client_access_token(w_pid)
            kp_link = f"/client/{w_pid}/?t={tok}"
            html = (
                "<!doctype html><html lang='ru'><head><meta charset='utf-8'>"
                "<meta name='viewport' content='width=device-width,initial-scale=1'>"
                f"<title>Вагон 2 · Изоляция объекта #{w_pid}</title></head>"
                "<body style='margin:0;background:#050914;color:#e2e8f0;font-family:system-ui;padding:24px;'>"
                "<div style='max-width:980px;margin:auto;'>"
                "<div style='display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:14px;'>"
                f"<h1 style='margin:0;font-size:20px;'>Вагон 2 · Только объект #{w_pid}: {w_name}</h1>"
                f"<a href='{kp_link}' style='padding:9px 14px;border-radius:9px;background:#10b981;color:#020617;text-decoration:none;font-size:12px;font-weight:800;'>Открыть КП и поиск решений &rarr;</a></div>"
                "<div style='background:#0b1222;border:1px solid #1e293b;border-radius:12px;overflow:hidden;margin-bottom:14px;'>"
                "<table style='width:100%;border-collapse:collapse;font-size:13px;'>"
                "<thead><tr style='background:#0f172a;color:#94a3b8;text-align:left;'>"
                "<th style='padding:9px;width:42px;'>№</th><th style='padding:9px;'>Позиция (без смешивания с прошлыми)</th>"
                "<th style='padding:9px;text-align:right;'>Кол-во</th></tr></thead>"
                f"<tbody>{trs}</tbody></table></div>"
                "<div style='background:#0b1222;border:1px solid #0284c766;border-radius:12px;padding:12px 14px;font-size:13px;color:#cbd5e1;'>"
                f"<b>Опора для клиента по «{w_name}»:</b> загруженный лист принят без подмешивания прошлых проектов "
                f"(выделено строк: {len(own_rows)}). Дальше можно уточнить недостающие размеры/марки и сразу зафиксировать предварительное КП по ссылке выше."
                "</div></div></body></html>"
            )
            return HttpResponse(html)

        standby_guarded = (
            request.path == "/"
            or request.path.startswith((
                "/wagon/",
                "/tasks/grid/",
                "/warehouse/",
                "/turtle-audit/",
                "/site-issues/",
                "/prorab/",
                "/journals/",
                "/nodes/",
                "/ks2-ks3/",
                "/site-compass/",
                "/foreman-lab/",
                "/executive-summary/",
            ))
        )
        if standby_guarded:
            from storage_control.services.fleet_standby_dispatcher import get_fleet_state
            if get_fleet_state()["mode"] == "STANDBY":
                return HttpResponse(
                    "<!doctype html><html lang='ru'><head><meta charset='utf-8'>"
                    "<meta name='viewport' content='width=device-width,initial-scale=1'>"
                    "<title>STANDBY</title></head>"
                    "<body style='margin:0;background:#050914;color:#e2e8f0;font-family:system-ui;padding:32px;'>"
                    "<div style='max-width:700px;margin:auto;background:#0b1222;border:1px solid #38bdf8;border-radius:16px;padding:24px;'>"
                    "<div style='font-size:11px;font-weight:800;color:#38bdf8;'>STANDBY</div>"
                    "<h1 style='margin:8px 0;font-size:21px;'>Открытых объектов нет — ожидание нового проекта</h1>"
                    "<div style='display:flex;gap:10px;flex-wrap:wrap;margin-top:14px;'>"
                    "<a href='/intake/' style='padding:10px 14px;border-radius:10px;background:#10b981;color:#020617;text-decoration:none;font-size:13px;font-weight:800;'>/intake/</a>"
                    "<a href='/manager-project/' style='padding:10px 14px;border-radius:10px;border:1px solid #334155;color:#e2e8f0;text-decoration:none;font-size:13px;'>/manager-project/</a>"
                    "<a href='/eternity/' style='padding:10px 14px;border-radius:10px;border:1px solid #334155;color:#94a3b8;text-decoration:none;font-size:13px;'>/eternity/</a>"
                    "</div></div></body></html>"
                )
        if request.path == "/turtle-audit/":
            from storage_control.models import KeyChangeAuditLog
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
            elif casc and str(casc).isdigit():
                t_pid = int(casc)
            else:
                last_p = PortalComposerProfile.objects.order_by("-id").first()
                t_pid = last_p.id if last_p else 0

            prof = PortalComposerProfile.objects.filter(id=t_pid).first()
            t_name = prof.customer_name if prof else f"Объект #{t_pid}"
            rows = []
            for r in PurchaseRequest.objects.filter(material_name__startswith=f"[#{t_pid} ").order_by("id")[:80]:
                clean = _strip_prefix(r.material_name)
                if clean and not _is_stamp_line(clean):
                    rows.append((clean, float(r.required_qty or 0.0), r.unit or "шт."))

            trs = "".join(
                f"<tr style='border-bottom:1px solid #1e293b;'>"
                f"<td style='padding:9px;'>{i}</td>"
                f"<td style='padding:9px;color:#38bdf8;'>{nm}</td>"
                f"<td style='padding:9px;text-align:right;font-weight:700;'>{qty:g} {un}</td></tr>"
                for i, (nm, qty, un) in enumerate(rows, start=1)
            ) or (
                "<tr><td colspan='3' style='padding:12px;color:#94a3b8;'>"
                "По активному объекту нет строк замера — старый квартирный шаблон отключён.</td></tr>"
            )
            page = (
                "<!doctype html><html lang='ru'><head><meta charset='utf-8'>"
                f"<title>Аудит Черепахи · #{t_pid}</title></head>"
                "<body style='margin:0;background:#050914;color:#e2e8f0;font-family:system-ui;padding:24px;'>"
                "<div style='max-width:980px;margin:auto;'>"
                "<div style='display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;margin-bottom:14px;'>"
                f"<h1 style='margin:0;font-size:20px;'>Аудит Черепахи · #{t_pid}: {t_name}</h1>"
                f"<a href='/manager-project/?client_id={t_pid}' style='padding:8px 13px;border-radius:8px;background:#0284c7;color:#fff;text-decoration:none;font-size:12px;font-weight:700;'>&larr; Менеджер проекта</a></div>"
                "<div style='background:#0b1222;border:1px solid #1e293b;border-radius:12px;overflow:hidden;'>"
                "<table style='width:100%;border-collapse:collapse;font-size:13px;'>"
                "<thead><tr style='background:#0f172a;color:#94a3b8;text-align:left;'>"
                "<th style='padding:9px;width:44px;'>№</th><th style='padding:9px;'>Позиция активного объекта</th>"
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
        elif not is_staff and not verify_client_access_token(pid, tokens.get(str(pid), "")):
            return HttpResponseForbidden("Access denied")

        prof = PortalComposerProfile.objects.filter(id=pid).first()
        name = prof.customer_name if prof else f"Object #{pid}"
        raw_rows = list(
            PurchaseRequest.objects.filter(material_name__startswith=f"[#{pid} ")
            .order_by("id")[:80]
        )
        parsed_rows = []
        stamp_skipped = 0
        for r in raw_rows:
            clean = _strip_prefix(r.material_name)
            if clean and _is_stamp_line(clean):
                stamp_skipped += 1
            elif clean:
                parsed_rows.append({
                    "name": clean,
                    "qty": float(r.required_qty or 1.0),
                    "unit": r.unit or "шт.",
                })

        m_sc = re.search(r"M\s*(1\s*:\s*\d+)", name)
        scale = m_sc.group(1).replace(" ", "") if m_sc else "1:20"
        lines = [name] + [f"{x['name']} {x['qty']} {x['unit']}" for x in parsed_rows]
        bus = asyncio.run(run_always_on_engine(pid, name, lines, name, scale))
        tr = bus["triton"]
        tu = bus["turtle"]
        zh = bus["zhuk"]

        trace_html = render_pipeline_trace_html(
            build_client_pipeline_trace(pid, name, parsed_rows, stamp_skipped, bus)
        )
        paired = []
        for x in parsed_rows:
            nm = x["name"]
            if nm.startswith("[ЛИСТ] "):
                paired.append([nm[7:].strip(), "Принято с листа"])
            elif nm.startswith("[+ЛОГИКА] ") and paired:
                paired[-1][1] = nm[10:].strip()
            else:
                paired.append([f"{nm} ({x['qty']:g} {x['unit']})", "По ведомости объекта"])

        spec_html = "".join(
            f"<tr style='border-bottom:1px solid #e2e8f0;'>"
            f"<td style='padding:9px 10px;color:#64748b;'>{i}</td>"
            f"<td style='padding:9px 10px;font-weight:600;color:#0f172a;'>{sheet_txt}</td>"
            f"<td style='padding:9px 10px;color:#0369a1;font-size:12px;'>{logic_txt}</td></tr>"
            for i, (sheet_txt, logic_txt) in enumerate(paired[:50], start=1)
        ) or (
            "<tr><td colspan='3' style='padding:10px;color:#64748b;'>"
            "Содержательные строки на листе не выделены.</td></tr>"
        )
        rebar_html = "".join(
            f"<li>&#216;{x['diam_mm']} мм: <b>{x['length_m']} п.м.</b> ({x['kg_per_m']} кг/м) = <b>{x['mass_kg']} кг</b></li>"
            for x in tu["rebar_spec"]
        )
        from storage_control.ops_models import OcrJob
        last_ocr = OcrJob.objects.filter(client_id=pid).order_by('-id').first()
        ocr_labels = {'PENDING': 'В очереди', 'RUNNING': 'В работе', 'DONE': 'Готово', 'FAILED': 'Ошибка'}
        ocr_badge_html = (
            f"<div style='margin-top:6px;font-size:12px;color:#0369a1;font-weight:600;'>"
            f"Фоновый OCR: {ocr_labels.get(last_ocr.status, last_ocr.status)}"
            f"{f' · стр.: {last_ocr.pages_processed}' if last_ocr.pages_processed else ''}</div>"
            if last_ocr else ''
        )
        total_fmt = f"{tr['estimate_rub']:,}".replace(",", " ")
        html = f"""<!doctype html><html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{name}</title></head>
<!-- KZH_V2_LIVE -->
<body style="margin:0;background:#f8fafc;color:#0f172a;font-family:system-ui;padding:22px;">
  <div style="max-width:1040px;margin:auto;">
    {trace_html}
    <div style="background:#fff;border:1px solid #e2e8f0;border-radius:16px;padding:20px;margin-bottom:16px;display:flex;justify-content:space-between;align-items:center;gap:14px;flex-wrap:wrap;">
      <div>
        <span style="background:#e0f2fe;color:#0369a1;padding:4px 10px;border-radius:999px;font-size:11px;font-weight:800;">ОБЪЕКТ #{pid} · ПОЗИЦИЙ СОКОЛА: {len(parsed_rows)} · МАСШТАБ {tu['scale']}</span>
        <h1 style="margin:8px 0 4px;font-size:21px;">{name}</h1>
        {ocr_badge_html}
        <div style="font-size:13px;color:#475569;">Бетон {zh['concrete_grade']}: <b>{tr['concrete_order_m3']} м&sup3;</b> &middot; Арматура: <b>{tr['rebar_order_kg']} кг</b> ({tu['kg_per_m3']} кг/м&sup3;) &middot; Опалубка: <b>{tr['formwork_m2']} м&sup2;</b></div>
      </div>
      <div style="text-align:right;">
        <div style="font-size:11px;color:#64748b;">Расчёт Тритона</div>
        <div style="font-size:28px;font-weight:900;color:#059669;">{total_fmt} &#8381;</div>
      </div>
    </div>
    <div style="background:#fff;border:1px solid #e2e8f0;border-radius:16px;overflow:hidden;margin-bottom:16px;">
      <div style="padding:12px 14px;background:#0f172a;color:#fff;font-size:13px;font-weight:700;">Позиции Сокола из загруженного файла (отсеяно штампа: {stamp_skipped})</div>
      <table style="width:100%;border-collapse:collapse;font-size:13px;">
        <thead><tr style="background:#f1f5f9;color:#334155;text-align:left;"><th style="padding:8px 10px;width:44px;">№</th><th style="padding:8px 10px;">Позиция / марка</th><th style="padding:8px 10px;text-align:right;">Кол-во</th></tr></thead>
        <tbody>{spec_html}</tbody>
      </table>
    </div>
    <div style="background:#fff;border:1px solid #e2e8f0;border-radius:14px;padding:14px;font-size:13px;">
      <b>Замер Черепахи по арматуре (ГОСТ, масштаб {tu['scale']}, вердикт {tu['verdict']}):</b>
      <ul style="margin:8px 0 0;padding-left:18px;line-height:1.6;">{rebar_html}</ul>
    </div>
  </div>
</body></html>"""
        return HttpResponse(html)
