import html
import re
from datetime import datetime
from urllib.parse import quote
from django.shortcuts import render
from storage_control.models import PortalComposerProfile, PurchaseRequest
from storage_control.services.active_client_sync import get_active_client
from storage_control.site_issue_resolver import (
    _is_stamp_line,
    _strip_prefix,
    extract_object_passport,
)

AOSR_PATHS = ("/export/aosr/", "/wagon/9/aosr/")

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
            rows = []
            qs = PurchaseRequest.objects.filter(
                material_name__startswith=f"[#{cid} "
            ).order_by("id")[:80]
            for r in qs:
                clean = _strip_prefix(r.material_name)
                if not clean or _is_stamp_line(clean):
                    continue
                if clean.startswith("[+ЛОГИКА] "):
                    continue
                if clean.startswith("[ЛИСТ] "):
                    clean = clean[7:].strip()
                rows.append((clean, float(r.required_qty or 1.0), r.unit or "шт."))
            return render(
                request,
                "individual_act.html",
                {
                    "cid": cid,
                    "obj_name": prof.customer_name if prof else f"Объект #{cid}",
                    "today": datetime.now().strftime("%d.%m.%Y"),
                    "customer": p.get("customer") or "______________________________",
                    "address": p.get("address") or "",
                    "rows": rows,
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
