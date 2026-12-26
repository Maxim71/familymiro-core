import asyncio, re
from storage_control.models import PortalComposerProfile, PurchaseRequest, KeyChangeAuditLog
from storage_control.services.finishing_estimator_yozhik import build_house_finishing_kp
from storage_control.services.turtle_geometry_auditor import audit_building_geometry

def parse_area_from_title(title: str, default: float = 90.0) -> float:
    m = re.search(r"(\d{2,3}(?:[.,]\d+)?)\s*(?:м2|м²|кв)", title or "", re.I)
    return float(m.group(1).replace(",", ".")) if m else default

def _cascade_target_id():
    from storage_control.models import KeyChangeAuditLog
    raw = KeyChangeAuditLog.objects.filter(scope='engine_cascade', canonical_key='ACTIVE_ENGINE_TARGET').values_list('old_alias', flat=True).first()
    return int(raw) if raw and str(raw).isdigit() else None

def get_active_client(profile_id: int | None = None) -> dict:
    prof = PortalComposerProfile.objects.filter(id=profile_id).first() if profile_id else PortalComposerProfile.objects.order_by("-id").first()
    if not prof:
        prof = PortalComposerProfile.objects.create(customer_name="Новый объект (90 м²)", domain_or_ip="127.0.0.1:8080")
    claimed_area = parse_area_from_title(prof.customer_name, 90.0)
    claimed_walls = round(claimed_area * 3.0, 1)
    geo = audit_building_geometry(claimed_floor_m2=claimed_area, claimed_walls_m2=claimed_walls)
    return {
        "id": prof.id,
        "name": prof.customer_name,
        "area_m2": geo["turtle_exact"]["floor_m2"] if claimed_area == 90.0 else claimed_area,
        "walls_m2": geo["turtle_exact"]["walls_net_m2"] if claimed_area == 90.0 else round(claimed_area * 2.55, 1),
        "turtle_verdict": geo["verdict"],
    }

async def async_register_and_sync_client(title: str) -> dict:
    clean = (title or "").strip()[:120] or "Новый заказчик (100 м²)"
    prof = await asyncio.to_thread(PortalComposerProfile.objects.create, customer_name=clean, domain_or_ip="127.0.0.1:8080")
    ctx = await asyncio.to_thread(get_active_client, prof.id)
    kp = await asyncio.to_thread(build_house_finishing_kp, area_m2=ctx["area_m2"], client_name=clean, save_to_db=False)
    def _write_db():
        DocM = PurchaseRequest._meta.get_field("document").related_model
        doc = DocM.objects.order_by("-id").first()
        if doc:
            for r in kp["rows"]:
                PurchaseRequest.objects.get_or_create(document=doc, material_name=f"[#{prof.id} {clean[:28]}] {r['zone']}: {r['material']}"[:180], defaults={"required_qty": float(r["qty"]), "unit": r["unit"]})
        KeyChangeAuditLog.objects.create(action="ACTIVE_CLIENT_SWITCHED", canonical_key=f"CLIENT-{prof.id}", old_alias=f"AREA_{ctx['area_m2']}M2", new_alias=clean[:60], scope="yozhik_bus")
    await asyncio.to_thread(_write_db)
    return ctx

def register_and_sync_new_client(title: str) -> dict:
    return asyncio.run(async_register_and_sync_client(title))
