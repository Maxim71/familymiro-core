import json
import os
import threading
from pathlib import Path
from django.db import close_old_connections
from django.utils import timezone
from storage_control.ops_models import EdoEnvelope, OcrJob
from storage_control.services.auto_pdf_page_scaler import auto_read_pdf_adaptive
from storage_control.services.public_intake_pipeline import _ocr_pil_image

def enqueue_ocr_job(client_id: int, file_path: str) -> OcrJob:
    job = OcrJob.objects.create(client_id=int(client_id), file_path=str(file_path), status="PENDING")

    def _worker(job_id: int) -> None:
        close_old_connections()
        try:
            item = OcrJob.objects.filter(id=job_id).first()
            if not item:
                return
            item.status = "RUNNING"
            item.save(update_fields=["status"])
            p = Path(item.file_path)
            if not p.is_file():
                item.status = "FAILED"
                item.error_text = "Файл не найден на диске"
                item.finished_at = timezone.now()
                item.save(update_fields=["status", "error_text", "finished_at"])
                return
            lines, meta = auto_read_pdf_adaptive(p, ocr_fn=_ocr_pil_image)
            item.status = "DONE"
            item.pages_processed = int(meta.get("processed_pages") or 0)
            item.result_summary = f"strategy={meta.get('strategy')}, lines={len(lines)}, lintels={meta.get('lintels_found')}"
            item.finished_at = timezone.now()
            item.save(update_fields=["status", "pages_processed", "result_summary", "finished_at"])
        except Exception as exc:
            OcrJob.objects.filter(id=job_id).update(
                status="FAILED",
                error_text=str(exc)[:235],
                finished_at=timezone.now(),
            )
        finally:
            close_old_connections()

    threading.Thread(target=_worker, args=(job.id,), daemon=True).start()
    return job

def queue_edo_envelope(client_id: int, provider: str, doc_kind: str, recipient_inn: str, title: str) -> EdoEnvelope:
    prov = provider.upper() if provider.upper() in ("DIADOC", "SBIS") else "DIADOC"
    token_env = "DIADOC_API_KEY" if prov == "DIADOC" else "SBIS_ACCESS_TOKEN"
    has_live_key = bool(os.environ.get(token_env, "").strip())
    payload = {
        "provider": prov,
        "client_id": int(client_id),
        "doc_kind": (doc_kind or "AOSR").upper()[:32],
        "recipient_inn": (recipient_inn or "").strip()[:16],
        "title": (title or "")[:120],
        "transport": "LIVE_API_READY" if has_live_key else "DRY_RUN_NO_TOKEN",
    }
    return EdoEnvelope.objects.create(
        client_id=int(client_id),
        provider=prov,
        doc_kind=payload["doc_kind"],
        recipient_inn=payload["recipient_inn"],
        status="READY_TO_SEND" if has_live_key else "QUEUED_DRY_RUN",
        payload_json=json.dumps(payload, ensure_ascii=False),
    )
