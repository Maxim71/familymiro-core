from storage_control.services.dag_montecarlo_engine import run_yozhik_dag_montecarlo

class YozhikPulseMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.path.startswith(("/engine/", "/prorab/", "/manager/")):
            try:
                pulse = run_yozhik_dag_montecarlo(brigade=request.GET.get("brigade", "DEFAULT"))
                request.yozhik_pulse = pulse
            except Exception:
                request.yozhik_pulse = None
        response = self.get_response(request)
        if getattr(request, "yozhik_pulse", None):
            response["X-Yozhik-OnTime-Prob"] = f"{request.yozhik_pulse['prob_on_time_pct']}%"
            response["X-Yozhik-Brigade-Pace"] = str(request.yozhik_pulse["brigade_pace_k"])
        return response
