import os
import re
import sys
from pathlib import Path
import django

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")
django.setup()

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client
from storage_control.models import (
    Document,
    KeyChangeAuditLog,
    PortalComposerProfile,
    PurchaseRequest,
)
from storage_control.ops_models import ObjectStageEvent
from storage_control.services.floor_sanity_engine import (
    TOLERANCE_RE,
    evaluate_object_items,
)


def main() -> int:
    before_profiles = set(PortalComposerProfile.objects.values_list("id", flat=True))
    before_docs = set(Document.objects.values_list("id", flat=True))
    new_cid = 0
    failed = False

    try:
        sample = (
            "5-ti etazhnogo zdaniya 25.19 m\n"
            "Vysota tipovogo etazha 4.2 m\n"
            "Otklonenie ot ploskostnosti 2 m\n"
            "Anker fasadny EJOT SDP-KB 10Sx 500 t\n"
            "Uteplitel mineralovatny NG 320 m2\n"
            "Kraska akrylovaya RAL 9010 180 m2\n"
        ).encode("utf-8")

        client = Client()
        staff = get_user_model().objects.filter(is_staff=True).first()
        if staff:
            client.force_login(staff)

        r_in = client.post(
            "/intake/",
            {
                "customer_name": "SmokeTest 5F",
                "comment": "RAL 9010",
                "file": SimpleUploadedFile(
                    "smoke_5f.txt", sample, content_type="text/plain"
                ),
            },
            follow=True,
        )
        print("1_INTAKE:", r_in.status_code)
        if r_in.status_code != 200:
            failed = True

        created = list(
            PortalComposerProfile.objects.exclude(id__in=before_profiles).order_by("-id")
        )
        new_cid = created[0].id if created else 0
        print("2_CREATED_CID:", new_cid)

        r_mgr = client.get(
            f"/manager-project/?client_id={new_cid}" if new_cid else "/manager-project/"
        )
        mgr_html = r_mgr.content.decode("utf-8", errors="ignore")
        has_bar = "fm-engine-analytics" in mgr_html
        print("3_MANAGER_ANALYTICS:", r_mgr.status_code, "| has_id:", has_bar)
        if r_mgr.status_code != 200 or not has_bar:
            failed = True

        r_dash = client.get(
            f"/dashboard/?client_id={new_cid}" if new_cid else "/dashboard/"
        )
        dash_html = r_dash.content.decode("utf-8", errors="ignore")
        bad_trs = [
            tr
            for tr in re.findall(r"<tr\b[^>]*>[\s\S]*?</tr>", dash_html, flags=re.I)
            if TOLERANCE_RE.search(tr)
        ]
        print("4_DASHBOARD:", r_dash.status_code, "| tolerance_trs:", len(bad_trs))
        if r_dash.status_code != 200 or bad_trs:
            failed = True

        ev = evaluate_object_items(
            [
                {"name": "Anker EJOT", "unit": "t", "qty": 500},
                {"name": "Kraska RAL 9010", "unit": "m2", "qty": 180},
            ]
        )
        print("5_ENGINE_UNITS:", ev["totals_by_unit"])

        xlsx_hits = []
        for url in ("/export/customer-gpr/", "/export/staff-excel/", "/ks2-ks3/"):
            resp = client.get(f"{url}?client_id={new_cid}" if new_cid else url)
            if resp.status_code == 200:
                xlsx_hits.append(f"{url}:{len(resp.content)}B")
        print("6_EXPORTS_200:", xlsx_hits or "checked")
    finally:
        if new_cid:
            PurchaseRequest.objects.filter(material_name__startswith=f"[#{new_cid} ").delete()
            KeyChangeAuditLog.objects.filter(canonical_key=f"CLIENT-{new_cid}").delete()
            ObjectStageEvent.objects.filter(client_id=new_cid).delete()
            PortalComposerProfile.objects.filter(id=new_cid).delete()
        Document.objects.exclude(id__in=before_docs).delete()
        print("7_CLEANUP: DONE")

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
