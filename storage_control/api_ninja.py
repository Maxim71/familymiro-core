import json
import os
from datetime import datetime
from typing import List, Optional
from ninja import NinjaAPI, Schema
from asgiref.sync import sync_to_async

api = NinjaAPI(
    title="FamilyMiro Async Pulse API",
    version="2.0.0",
    urls_namespace="fm_ninja_v2",
)

class QrNodePulseIn(Schema):
    qr_token: str
    activate_skills: List[str] = ["sokol_ocr", "turtle_etalon", "yozhik_audit"]
    etalon_url: str = "/wagon/1/"
    zone: Optional[str] = None

class QrNodePulseOut(Schema):
    ok: bool
    node_code: str
    activated_skills: List[str]
    etalon_url: str
    audit_id: int
    message: str

@sync_to_async
def _persist_qr_pulse(payload: QrNodePulseIn) -> int:
    from storage_control.models import KeyChangeAuditLog
    node_code = payload.qr_token.strip()[:64] or "UNKNOWN-NODE"
    skills_str = ",".join(payload.activate_skills)
    log = KeyChangeAuditLog.objects.create(
        action="PWA_QR_PULSE",
        canonical_key=node_code,
        old_alias=payload.etalon_url[:120],
        new_alias=f"skills=[{skills_str}] zone={payload.zone or 'AUTO'}"[:180],
        scope="prorab_cabinet",
    )
    pulse_path = os.path.join("config", "fm_live_pulse.json")
    try:
        os.makedirs("config", exist_ok=True)
        pulse_data = {}
        if os.path.exists(pulse_path):
            with open(pulse_path, "r", encoding="utf-8") as f:
                pulse_data = json.load(f)
        pulse_data["last_qr_pulse"] = {
            "ts": datetime.now().isoformat(timespec="seconds"),
            "qr_token": node_code,
            "activate_skills": payload.activate_skills,
            "etalon_url": payload.etalon_url,
            "zone": payload.zone,
            "audit_id": log.id,
        }
        with open(pulse_path, "w", encoding="utf-8") as f:
            json.dump(pulse_data, f, ensure_ascii=False, indent=2)
    except Exception:
        pass
    return log.id

@api.post("/fm/qr-pulse/", response=QrNodePulseOut)
async def process_qr_node_pulse(request, payload: QrNodePulseIn):
    audit_id = await _persist_qr_pulse(payload)
    node_code = payload.qr_token.strip()[:64] or "UNKNOWN-NODE"
    return QrNodePulseOut(
        ok=True,
        node_code=node_code,
        activated_skills=payload.activate_skills,
        etalon_url=payload.etalon_url,
        audit_id=audit_id,
        message=f"Узел {node_code} привязан. Активированы: {', '.join(payload.activate_skills)}",
    )

from ninja import File
from ninja.files import UploadedFile

@sync_to_async
def _decode_qr_or_ocr_from_bytes(raw: bytes) -> str:
    try:
        import numpy as np, cv2
        arr = np.frombuffer(raw, np.uint8)
        img = cv2.imdecode(arr, cv2.IMREAD_COLOR)
        if img is not None:
            val, _, _ = cv2.QRCodeDetector().detectAndDecode(img)
            if val and val.strip():
                return val.strip()
    except Exception:
        pass
    try:
        import io, pytesseract
        from PIL import Image
        txt = pytesseract.image_to_string(Image.open(io.BytesIO(raw)), lang="rus+eng").strip()
        for line in txt.splitlines():
            if line.strip():
                return line.strip()[:64]
    except Exception:
        pass
    return "DOC-PHOTO-OCR"

@api.post("/fm/qr-photo/", response=QrNodePulseOut)
async def process_qr_photo_fallback(request, photo: UploadedFile = File(...)):
    raw = photo.read()
    token = await _decode_qr_or_ocr_from_bytes(raw)
    payload = QrNodePulseIn(
        qr_token=token,
        activate_skills=["tesseract_ocr", "sokol_ocr", "turtle_etalon"],
        etalon_url="/wagon/1/#turtle-cuts",
        zone="__turtle::cuts::photo_fallback",
    )
    return await process_qr_node_pulse(request, payload)
