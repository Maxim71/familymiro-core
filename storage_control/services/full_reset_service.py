import json
from pathlib import Path

from django.http import JsonResponse

DATA_FILES = [
    Path("storage_control/data/prorab_nodes_inbox.json"),
    Path("storage_control/data/pinned_addons.json"),
]

def run_full_reset():
    from storage_control.models import PurchaseRequest
    from storage_control.ops_models import ObjectStageEvent

    pr_deleted, _ = PurchaseRequest.objects.all().delete()
    ev_deleted, _ = ObjectStageEvent.objects.all().delete()
    for fp in DATA_FILES:
        fp.parent.mkdir(parents=True, exist_ok=True)
        fp.write_text("{}", encoding="utf-8")
    return {
        "ok": True,
        "deleted_purchase_requests": pr_deleted,
        "deleted_stage_events": ev_deleted,
        "cleared_files": [str(fp) for fp in DATA_FILES],
    }

def handle_full_reset_request(request):
    return JsonResponse(run_full_reset())


def prune_old_profiles_keep_active():
    from storage_control.models import PortalComposerProfile
    from storage_control.services.fleet_standby_dispatcher import get_fleet_state

    active_id = int(get_fleet_state().get("active_id") or 0)
    latest = PortalComposerProfile.objects.filter(id=active_id).first() if active_id else PortalComposerProfile.objects.order_by("-id").first()
    if not latest:
        return 0
    deleted, _ = PortalComposerProfile.objects.exclude(id=latest.id).delete()
    return deleted


def merge_continuation_into_active(source_cid: int):
    from storage_control.models import PurchaseRequest
    from storage_control.ops_models import ObjectStageEvent
    from storage_control.services.fleet_standby_dispatcher import get_fleet_state

    target_cid = int(get_fleet_state().get("active_id") or 0)
    if not target_cid or not source_cid or source_cid == target_cid:
        return {"ok": False, "target_cid": target_cid, "moved": 0}
    moved = 0
    prefix_re = re.compile(rf"^\[#{source_cid}\s+")
    for row in PurchaseRequest.objects.filter(material_name__startswith=f"[#{source_cid} "):
        row.material_name = prefix_re.sub(f"[#{target_cid} ", row.material_name, count=1)
        row.save(update_fields=["material_name"])
        moved += 1
    ObjectStageEvent.objects.filter(client_id=source_cid).update(client_id=target_cid)
    return {"ok": True, "target_cid": target_cid, "moved": moved}
