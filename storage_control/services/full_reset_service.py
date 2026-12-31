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
