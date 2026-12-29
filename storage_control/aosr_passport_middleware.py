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

class AosrPassportHeaderMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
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
