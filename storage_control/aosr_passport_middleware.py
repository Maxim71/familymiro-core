import re
from urllib.parse import quote
from storage_control.services.active_client_sync import get_active_client
from storage_control.site_issue_resolver import extract_object_passport

AOSR_PATHS = ("/export/aosr/", "/wagon/9/aosr/")

class AosrPassportHeaderMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        if not request.path.startswith(AOSR_PATHS):
            return response

        cid_raw = (request.GET.get("client_id") or "").strip()
        cid = int(cid_raw) if cid_raw.isdigit() else int(get_active_client()["id"])
        p = extract_object_passport(cid)
        if not any(p.values()):
            return response

        if p["doc_code"]:
            response["X-AOSR-Doc-Code"] = quote(p["doc_code"])
        if p["cadastral"]:
            response["X-AOSR-Cadastral"] = quote(p["cadastral"])
        if p["sro"]:
            response["X-AOSR-SRO"] = quote(p["sro"])

        ctype = response.get("Content-Type", "")
        if response.status_code == 200 and "text/html" in ctype and not getattr(response, "streaming", False):
            parts = []
            if p["doc_code"]:
                parts.append(f"<b>Шифр РД:</b> {p['doc_code']}")
            if p["customer"]:
                parts.append(f"<b>Заказчик:</b> {p['customer']}")
            if p["designer"]:
                parts.append(f"<b>Проектировщик:</b> {p['designer']}")
            if p["sro"]:
                parts.append(f"<b>СРО:</b> {p['sro']}")
            if p["cadastral"]:
                parts.append(f"<b>Кадастровый №:</b> {p['cadastral']}")
            if p["address"]:
                parts.append(f"<b>Адрес:</b> {p['address']}")
            if p["email"]:
                parts.append(f"<b>E-mail:</b> {p['email']}")
            header = (
                '<div style="border:2px solid #0f172a;background:#f8fafc;color:#0f172a;'
                'padding:12px 16px;margin:12px;font-family:system-ui;font-size:12px;line-height:1.55;">'
                '<div style="font-weight:800;letter-spacing:0.3px;margin-bottom:4px;">'
                f'ШАПКА АОСР · ПАСПОРТ ОБЪЕКТА #{cid}</div>'
                + " &nbsp;|&nbsp; ".join(parts)
                + "</div>"
            ).encode("utf-8")
            body = response.content
            if b"<body" in body:
                response.content = re.sub(rb"(<body[^>]*>)", rb"\1" + header, body, count=1)
                if "Content-Length" in response:
                    response["Content-Length"] = str(len(response.content))
        return response
