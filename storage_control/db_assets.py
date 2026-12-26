import hashlib
import pathlib
from django.http import HttpResponse, HttpResponseNotModified
from storage_control.models import KeyChangeAuditLog

ASSET_MAP = {
    "prorab.css": ("PRORAB_CSS", "text/css; charset=utf-8"),
    "prorab.js": ("PRORAB_JS", "application/javascript; charset=utf-8"),
}

def db_ui_asset_view(request, asset_name: str):
    spec = ASSET_MAP.get(asset_name)
    if not spec:
        return HttpResponse(status=404)
    key, ctype = spec
    body = (
        KeyChangeAuditLog.objects.filter(scope="ui_bundle_prorab", canonical_key=key)
        .values_list("new_alias", flat=True)
        .first()
        or ""
    )
    raw = body.encode("utf-8")
    etag = f'"{hashlib.sha256(raw).hexdigest()[:16]}"'
    if request.META.get("HTTP_IF_NONE_MATCH") == etag:
        resp = HttpResponseNotModified()
        resp["ETag"] = etag
        return resp
    resp = HttpResponse(raw, content_type=ctype)
    resp["ETag"] = etag
    resp["Cache-Control"] = "public, max-age=3600, must-revalidate"
    return resp
