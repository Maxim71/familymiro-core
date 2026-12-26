from django.contrib.auth import authenticate, login, logout
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.utils.http import url_has_allowed_host_and_scheme

INTERNAL_PREFIXES = (
    "/train/",
    "/eternity/",
    "/site-issues/",
    "/hub/",
    "/wagon/",
    "/manager-project/",
    "/manager/",
    "/warehouse/",
    "/journals/",
    "/nodes/",
    "/prorab/",
    "/prorab-cabinet/",
    "/assistant/",
    "/business/",
    "/engine/",
    "/full-path/",
    "/maneuver/",
    "/e2e-flow/",
    "/duty-marks/",
    "/turtle-audit/",
    "/executive-summary/",
    "/ks2-ks3/",
    "/site-compass/",
    "/foreman-lab/",
    "/photo-1c-hub/",
    "/stock-movement/",
    "/proxy-logs/",
    "/api/ninja/",
)

PUBLIC_EXACT = (
    "/staff-login/",
    "/staff-logout/",
)


class InternalStaffAuthMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        from storage_control.services.prorab_qr_pass import check_prorab_pass_request
        if check_prorab_pass_request(request) is not None:
            return self.get_response(request)
        path = request.path
        if path in PUBLIC_EXACT:
            return self.get_response(request)

        if path.startswith(INTERNAL_PREFIXES):
            user = getattr(request, "user", None)
            if not (user and user.is_authenticated and user.is_staff):
                if path.startswith("/api/"):
                    return JsonResponse(
                        {"detail": "Staff authentication required"},
                        status=401,
                    )
                return redirect(f"/staff-login/?next={path}")

        return self.get_response(request)


def staff_login_view(request):
    next_url = request.POST.get("next") or request.GET.get("next") or "/manager-project/"
    if not url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
        next_url = "/manager-project/"

    error = ""
    if request.method == "POST":
        username = (request.POST.get("username") or "").strip()
        password = request.POST.get("password") or ""
        user = authenticate(request, username=username, password=password)
        if user is not None and user.is_staff:
            login(request, user)
            return redirect(next_url)
        error = "Неверный логин/пароль или у учётной записи нет прав сотрудника (is_staff)."

    return render(request, "staff_login.html", {"next": next_url, "error": error})


def staff_logout_view(request):
    logout(request)
    return redirect("/")

def staff_csrf_failure_view(request, reason=""):
    from django.http import HttpResponseForbidden
    from django.shortcuts import redirect
    if request.path.startswith("/staff-login/"):
        nxt = request.GET.get("next") or "/manager-project/"
        return redirect(f"/staff-login/?next={nxt}")
    return HttpResponseForbidden(f"Ошибка проверки CSRF: {reason}")
