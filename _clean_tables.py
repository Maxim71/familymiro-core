import os
import shutil
from pathlib import Path
import django

os.environ["DJANGO_SETTINGS_MODULE"] = "core.settings"
django.setup()

from django.apps import apps

CLIENT_MODELS = [
    "Document",
    "ParsedPage",
    "PurchaseRequest",
    "PhotoIntake",
    "StockMovement",
    "KeyChangeAuditLog",
    "PortalComposerProfile",
    "ObjectStageEvent",
    "NodePhotoRecord",
    "OcrJob",
    "EdoEnvelope",
    "BimCrossLink",
]

execute = os.environ.get("FM_CLEAN_EXECUTE") == "1"
for name in CLIENT_MODELS:
    try:
        model = apps.get_model("storage_control", name)
    except LookupError:
        print(f"SKIP {name}")
        continue
    cnt = model.objects.count()
    if execute and cnt > 0:
        model.objects.all().delete()
        print(f"CLEANED {name}: {cnt} -> 0")
    else:
        print(f"DRY_RUN {name}: {cnt} rows")

media_dir = Path("media")
if execute and media_dir.is_dir():
    for item in media_dir.iterdir():
        if item.is_dir():
            shutil.rmtree(item, ignore_errors=True)
        else:
            item.unlink(missing_ok=True)
    for sub in ("intake", "node_photos", "eternity_vault"):
        (media_dir / sub).mkdir(parents=True, exist_ok=True)
    print("MEDIA_CLEANED_AND_SUBDIRS_READY")
