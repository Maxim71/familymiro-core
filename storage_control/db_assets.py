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
import json
from django.http import HttpResponse

def pwa_manifest_view(request):
    data = {
        "name": "FamilyMiro",
        "short_name": "FamilyMiro",
        "start_url": "/intake/",
        "display": "standalone",
        "background_color": "#050914",
        "theme_color": "#0f766e",
        "lang": "ru",
    }
    return HttpResponse(
        json.dumps(data, ensure_ascii=False, indent=2),
        content_type="application/manifest+json; charset=utf-8",
    )

def pwa_sw_view(request):
    js = (
        "const CACHE = 'fm-static-v1';\n"
        "self.addEventListener('install', (e) => { self.skipWaiting(); });\n"
        "self.addEventListener('activate', (e) => { e.waitUntil(self.clients.claim()); });\n"
        "self.addEventListener('fetch', (e) => {\n"
        "  const url = new URL(e.request.url);\n"
        "  if (e.request.method !== 'GET' || !url.pathname.startsWith('/assets/db/')) return;\n"
        "  e.respondWith(\n"
        "    caches.open(CACHE).then((c) =>\n"
        "      c.match(e.request).then((hit) => hit || fetch(e.request).then((r) => {\n"
        "        if (r.ok) c.put(e.request, r.clone());\n"
        "        return r;\n"
        "      }))\n"
        "    )\n"
        "  );\n"
        "});\n"
    )
    resp = HttpResponse(js, content_type="application/javascript; charset=utf-8")
    resp["Service-Worker-Allowed"] = "/"
    return resp
