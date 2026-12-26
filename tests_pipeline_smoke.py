import os
import django

os.environ["DJANGO_SETTINGS_MODULE"] = "core.settings"
django.setup()

from django.test import Client
from storage_control.client_access_adaptive import make_client_access_token
from storage_control.models import PortalComposerProfile

prof = PortalComposerProfile.objects.order_by("-id").first()
pid = prof.id if prof else 1
tok = make_client_access_token(pid)
client = Client(HTTP_HOST="localhost:8080")

r_denied = client.get(f"/client/{pid}/proposal/")
r_ok = client.get(f"/client/{pid}/proposal/?t={tok}")
body = r_ok.content.decode("utf-8", errors="ignore")
r_staff = client.get("/manager-project/")

checks = {
    "proposal_denied_without_token": r_denied.status_code == 403,
    "proposal_ok_with_token": r_ok.status_code == 200,
    "proposal_has_pipeline_trace": "turtleViewport" in body and "setTurtleZoom" in body,
    "manager_redirects_guest": r_staff.status_code == 302,
}
for k, v in checks.items():
    print(f"TEST {k}: {'PASS' if v else 'FAIL'}")
assert all(checks.values()), f"Failed checks: {checks}"
print("ALL_PIPELINE_SMOKE_TESTS_PASSED")
