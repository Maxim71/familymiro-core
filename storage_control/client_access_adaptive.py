import re
from django.core.signing import BadSignature, SignatureExpired, TimestampSigner
from django.http import HttpResponseForbidden

SIGNER = TimestampSigner(salt="familymiro.client.cabinet")
TOKEN_MAX_AGE = 60 * 60 * 24 * 30


def make_client_access_token(profile_id: int) -> str:
    return SIGNER.sign(str(int(profile_id)))


def verify_client_access_token(profile_id: int, token: str) -> bool:
    if not token:
        return False
    try:
        raw = SIGNER.unsign(token, max_age=TOKEN_MAX_AGE)
        return int(raw) == int(profile_id)
    except (BadSignature, SignatureExpired, ValueError):
        return False


def update_behavior_profile(request) -> dict:
    stats = dict(request.session.get("client_behavior") or {"visits": 0, "economy": 0, "visual": 0, "fast": 0})
    stats["visits"] = int(stats.get("visits", 0)) + 1
    q = request.GET
    if q.get("toggle_done") or q.get("blitz_ans") == "loggia_no":
        stats["economy"] = int(stats.get("economy", 0)) + 2
    if q.get("view") == "kp" or q.get("blitz"):
        stats["visual"] = int(stats.get("visual", 0)) + 2
    if q.get("yozhik_add") or q.get("approve_addon"):
        stats["fast"] = int(stats.get("fast", 0)) + 2
    request.session["client_behavior"] = stats

    scores = {"economy": stats["economy"], "visual": stats["visual"], "fast": stats["fast"]}
    mode = max(scores, key=scores.get) if max(scores.values()) > 0 else "balanced"
    presets = {
        "economy": {
            "label": "Режим экономии и прозрачного контроля",
            "accent": "#15803d",
            "bg": "#f0fdf4",
            "links": [("?toggle_done=0", "Исключить готовый узел"), ("?blitz_ans=loggia_no", "Пересчитать без доп. зон"), ("/partner-seo/", "Цены Лиги -12..18%")],
        },
        "visual": {
            "label": "Режим детального КП и фото-приёмки",
            "accent": "#0369a1",
            "bg": "#f0f9ff",
            "links": [("?view=kp", "Полный лист КП"), ("?blitz=1", "Блиц-уточнение Ёжика"), ("/partner-seo/", "Каталог материалов")],
        },
        "fast": {
            "label": "Быстрый режим согласования изменений",
            "accent": "#6d28d9",
            "bg": "#f5f3ff",
            "links": [("?yozhik_add=Тёплый пол 12 м2", "+ Добавить работу через Ёжика"), ("?view=kp", "Итоговая сумма"), ("/partner-seo/", "Поставщики")],
        },
        "balanced": {
            "label": "Стандартный кабинет заказчика",
            "accent": "#0f172a",
            "bg": "#f8fafc",
            "links": [("?view=kp", "Смета / КП"), ("?blitz=1", "Уточнить с Ёжиком"), ("/partner-seo/", "Подбор материалов")],
        },
    }
    return {"mode": mode, "visits": stats["visits"], **presets[mode]}


class ClientTokenAndAdaptiveStyleMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        m = re.match(r"^/client/(\d+)/(?:proposal/)?$", request.path)
        if m:
            pid = int(m.group(1))
            user = getattr(request, "user", None)
            is_staff = bool(user and user.is_authenticated and user.is_staff)
            sess = getattr(request, "session", None)
            tokens = dict((sess.get("client_tokens") if sess is not None else None) or {})
            q_tok = (request.GET.get("t") or "").strip()

            if q_tok and verify_client_access_token(pid, q_tok):
                tokens[str(pid)] = q_tok
                request.session["client_tokens"] = tokens
                request.session["active_client_id"] = pid
            elif not is_staff and not verify_client_access_token(pid, tokens.get(str(pid), "")):
                return HttpResponseForbidden(
                    "Доступ к личному кабинету ограничен: откройте вашу персональную подписанную ссылку."
                )

            profile = update_behavior_profile(request)
            response = self.get_response(request)
            ctype = response.get("Content-Type", "")
            if response.status_code == 200 and "text/html" in ctype and not getattr(response, "streaming", False):
                nav_links = "".join(
                    f'<a href="{href}" style="padding:5px 10px;border-radius:8px;background:#fff;border:1px solid {profile["accent"]}44;color:{profile["accent"]};text-decoration:none;font-size:12px;font-weight:700;">{title}</a>'
                    for href, title in profile["links"]
                )
                bar = (
                    f'<div style="background:{profile["bg"]};border-bottom:2px solid {profile["accent"]}33;padding:8px 16px;'
                    f'display:flex;justify-content:space-between;align-items:center;gap:10px;flex-wrap:wrap;font-family:system-ui;">'
                    f'<span style="font-size:12px;font-weight:800;color:{profile["accent"]};">{profile["label"]} (визит #{profile["visits"]})</span>'
                    f'<div style="display:flex;gap:6px;flex-wrap:wrap;">{nav_links}</div></div>'
                ).encode("utf-8")
                body = response.content
                if b"<body" in body:
                    response.content = re.sub(rb"(<body[^>]*>)", rb"\1" + bar, body, count=1)
                    if "Content-Length" in response:
                        response["Content-Length"] = str(len(response.content))
            return response

        return self.get_response(request)
