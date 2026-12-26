from storage_control.models import KeyChangeAuditLog
import json

def _read_post_data(request):
    ctype = (request.content_type or "").lower()
    if "application/json" in ctype:
        try:
            data = json.loads((request.body or b"{}").decode("utf-8"))
            return data if isinstance(data, dict) else {}
        except Exception:
            return {}
    return request.POST

from datetime import datetime
from pathlib import Path
from django.conf import settings
from django.shortcuts import redirect, render
from django.utils.text import get_valid_filename
from storage_control.models import PortalComposerProfile
from storage_control.ops_models import EdoEnvelope, NodePhotoRecord, ObjectStageEvent, OcrJob
from storage_control.services.active_client_sync import get_active_client
from storage_control.services.ops_queue_and_edo import enqueue_ocr_job, queue_edo_envelope
from storage_control.services.prorab_procurement_behavior import build_prorab_buy_plan
from storage_control.site_issue_resolver import build_full_nodes_map

ALLOWED_IMG = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}

def prorab_cabinet_view(request):
    profiles = list(PortalComposerProfile.objects.order_by("-id")[:25])
    req_cid = (request.GET.get("client_id") or "").strip()
    if req_cid.isdigit():
        cid = int(req_cid)
        request.session["active_client_id"] = cid
    else:
        cid = int(request.session.get("active_client_id") or get_active_client()["id"])

    ctx = get_active_client(cid)
    nodes = list(build_full_nodes_map(cid, ctx["name"]).values())

    if request.method == "POST":
        payload = _read_post_data(request)
        act = str(payload.get("prorab_action") or "").strip()
        actor = request.user.username if getattr(request, "user", None) and request.user.is_authenticated else "prorab"
        if act == "upload_photo":
            photo = request.FILES.get("node_photo")
            node_code = (request.POST.get("node_code") or "GENERAL").strip()[:48]
            caption = (request.POST.get("caption") or node_code).strip()[:200]
            if photo and Path(photo.name).suffix.lower() in ALLOWED_IMG:
                safe = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{get_valid_filename(Path(photo.name).name)}"
                dest_dir = Path(settings.MEDIA_ROOT) / "node_photos" / str(cid)
                dest_dir.mkdir(parents=True, exist_ok=True)
                with (dest_dir / safe).open("wb") as fh:
                    for ch in photo.chunks():
                        fh.write(ch)
                NodePhotoRecord.objects.create(
                    client_id=cid,
                    node_code=node_code,
                    filename=safe,
                    caption=caption,
                    uploaded_by=actor,
                )
                ObjectStageEvent.objects.create(
                    client_id=cid,
                    stage_action="PRORAB_PHOTO_SAVED",
                    note=f"{node_code}: {caption}",
                    actor=actor,
                )
        elif act == "queue_ocr":
            doc_file = request.FILES.get("ocr_pdf")
            if doc_file:
                dest_dir = Path(settings.MEDIA_ROOT) / "intake"
                dest_dir.mkdir(parents=True, exist_ok=True)
                safe = f"{datetime.now().strftime('%Y%m%d_%H%M%S')}_{get_valid_filename(Path(doc_file.name).name)}"
                full_path = dest_dir / safe
                with full_path.open("wb") as fh:
                    for ch in doc_file.chunks():
                        fh.write(ch)
                enqueue_ocr_job(cid, str(full_path))
        elif act == "order_material":
            mat_note = (payload.get("material_note") or "").strip()[:220]
            if mat_note:
                ObjectStageEvent.objects.create(
                    client_id=cid,
                    stage_action="PRORAB_ORDER_SENT",
                    note=mat_note,
                    actor=actor,
                )
        elif act == "send_edo":
            queue_edo_envelope(
                client_id=cid,
                provider=payload.get("provider") or "DIADOC",
                doc_kind=payload.get("doc_kind") or "AOSR",
                recipient_inn=payload.get("recipient_inn") or "",
                title=ctx["name"],
            )
        return redirect(f"/prorab-cabinet/?client_id={cid}")

    return render(
        request,
        "prorab_cabinet.html",
        {
            "client": ctx,
            "profiles": profiles,
            "nodes": nodes,
            "photos": list(NodePhotoRecord.objects.filter(client_id=cid).order_by("-id")[:12]),
            "ocr_jobs": list(OcrJob.objects.filter(client_id=cid).order_by("-id")[:8]),
            "edo_list": list(EdoEnvelope.objects.filter(client_id=cid).order_by("-id")[:8]),
            "events": list(ObjectStageEvent.objects.filter(client_id=cid).order_by("-id")[:10]),
            "buy_plan": build_prorab_buy_plan(cid),
            "db_css": (KeyChangeAuditLog.objects.filter(scope="ui_bundle_prorab", canonical_key="PRORAB_CSS").values_list("new_alias", flat=True).first() or ""),
            "db_js": (KeyChangeAuditLog.objects.filter(scope="ui_bundle_prorab", canonical_key="PRORAB_JS").values_list("new_alias", flat=True).first() or ""),
        },
    )
