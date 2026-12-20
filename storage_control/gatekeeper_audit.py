from django.test import Client
from storage_control.services.dag_montecarlo_engine import load_and_validate_yaml

AUDIT_URLS = [
    "/", "/train/", "/hub/", "/wagon/1/", "/wagon/2/", "/wagon/3/", "/wagon/9/",
    "/wagon/9/aosr/?doc_id=82", "/docs/fm/cube/", "/journals/", "/prorab/",
    "/assistant/", "/client/", "/seo-feed/", "/partner-seo/", "/business/",
    "/warehouse/m15/", "/full-path/", "/maneuver/", "/classic/", "/classic/", "/api/wagon1/jsonld/?doc_id=82"
]

def run_full_route_audit() -> dict:
    dag = load_and_validate_yaml()
    c = Client(HTTP_HOST="localhost:8080", raise_request_exception=False)
    statuses = {u: c.get(u).status_code for u in AUDIT_URLS}
    broken = {u: code for u, code in statuses.items() if code != 200}
    return {
        "verdict": "PASS_200_ALL_ROUTES" if not broken else "BLOCKED_BROKEN_ROUTES",
        "total_checked": len(statuses),
        "broken_count": len(broken),
        "broken": broken,
        "yaml_sha256": dag["integrity_sha256"],
        "routes": statuses,
    }
