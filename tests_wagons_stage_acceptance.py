import os
import pathlib
import django

os.environ["DJANGO_SETTINGS_MODULE"] = "core.settings"
django.setup()

from django.conf import settings
from django.contrib.auth import get_user_model
from django.test import Client
from storage_control.client_access_adaptive import make_client_access_token
from storage_control.models import KeyChangeAuditLog, PortalComposerProfile
from storage_control.services.eternity_vault import is_object_archived
from storage_control.services.vault_binary_pack import has_binary_vault, unpack_binary_vault

User = get_user_model()
staff, _ = User.objects.get_or_create(
    username="_tmp_acceptance_staff",
    defaults={"is_staff": True, "is_active": True},
)
staff.is_staff = True
staff.is_active = True
staff.save(update_fields=["is_staff", "is_active"])

prof = PortalComposerProfile.objects.create(
    customer_name="ТЕСТ КЖ Перемычки (автоприёмка 1-9)",
    domain_or_ip="localhost:8080",
    bot_username="@smoke_test",
)
pid = prof.id
tok = make_client_access_token(pid)
guest = Client(HTTP_HOST="localhost:8080")
mgr = Client(HTTP_HOST="localhost:8080")
mgr.force_login(staff)

try:
    r_no_tok = guest.get(f"/client/{pid}/proposal/")
    r_with_tok = guest.get(f"/client/{pid}/proposal/?t={tok}")
    r_guest_mgr = guest.get("/manager-project/")

    # Stage 1: locked before KP confirmation, fact must stay 0%
    mgr.post("/manager-project/", {"client_id": pid, "stage_action": "record_real_fact", "fact_note": "до КП"})
    body_locked = mgr.get(f"/manager-project/?client_id={pid}").content.decode("utf-8", errors="ignore")

    # Stage 2: send KP -> rollback to 1 -> send KP -> confirm KP
    mgr.post("/manager-project/", {"client_id": pid, "stage_action": "send_kp"})
    mgr.post("/manager-project/", {"client_id": pid, "stage_action": "rollback_to_1"})
    mgr.post("/manager-project/", {"client_id": pid, "stage_action": "send_kp"})
    mgr.post("/manager-project/", {"client_id": pid, "stage_action": "confirm_kp"})

    # Stage 3 & 4: issue task, record real fact after KP, release closing acts
    mgr.post("/manager-project/", {"client_id": pid, "stage_action": "issue_prorab_task"})
    mgr.post("/manager-project/", {"client_id": pid, "stage_action": "record_real_fact", "fact_note": "Армирование ПБ-1"})
    mgr.post("/manager-project/", {"client_id": pid, "stage_action": "release_closing_acts"})
    body_done = mgr.get(f"/manager-project/?client_id={pid}").content.decode("utf-8", errors="ignore")

    # Move to Eternity (.bin) and unpack back
    mgr.post("/manager-project/", {"client_id": pid, "stage_action": "archive_to_vault", "fact_note": "Тест архива"})
    archived_ok = is_object_archived(pid) and has_binary_vault(pid)
    unpack_res = unpack_binary_vault(pid)
    restored_ok = bool(unpack_res["ok"]) and not is_object_archived(pid)

    results = {
        "guest_proposal_denied_403": r_no_tok.status_code == 403,
        "client_proposal_with_token_200": r_with_tok.status_code == 200,
        "guest_manager_redirect_302": r_guest_mgr.status_code == 302,
        "stage1_fact_stays_zero_before_kp": "0%" in body_locked,
        "stage3_4_fact_advances_after_kp": "20%" in body_done,
        "eternity_bin_archived": archived_ok,
        "eternity_bin_unpacked": restored_ok,
    }
    for k, v in results.items():
        print(f"ACCEPTANCE {k}: {'PASS' if v else 'FAIL'}")
    assert all(results.values()), f"Failed: {results}"
    print("ALL_WAGONS_1_TO_9_ACCEPTANCE_PASSED")
finally:
    KeyChangeAuditLog.objects.filter(canonical_key__contains=str(pid)).delete()
    KeyChangeAuditLog.objects.filter(scope__endswith=f"_{pid}").delete()
    prof.delete()
    staff.delete()
    bin_file = pathlib.Path(settings.MEDIA_ROOT) / "eternity_vault" / f"object_{pid}.bin"
    if bin_file.exists():
        bin_file.unlink()
