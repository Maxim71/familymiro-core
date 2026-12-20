import re
from storage_control.models import PortalComposerProfile, PurchaseRequest, KeyChangeAuditLog
from storage_control.services.finishing_estimator_yozhik import build_house_finishing_kp

def parse_area_from_title(title: str, default: float = 90.0) -> float:
    m = re.search(r"(\d{2,3}(?:[.,]\d+)?)\s*(?:\u043c2|\u043c\u00b2|\u043a\u0432)", title or "", re.I)
    return float(m.group(1).replace(",", ".")) if m else default

def get_active_client() -> dict:
    prof = PortalComposerProfile.objects.order_by("-id").first()
    if not prof:
        prof = PortalComposerProfile.objects.create(customer_name="\u041d\u043e\u0432\u044b\u0439 \u043e\u0431\u044a\u0435\u043a\u0442 (90 \u043c\u00b2)", domain_or_ip="127.0.0.1:8080")
    area = parse_area_from_title(prof.customer_name, 90.0)
    walls = 270.0 if area == 90.0 else round(area * 2.7, 1)
    return {"id": prof.id, "name": prof.customer_name, "area_m2": area, "walls_m2": walls}

def register_and_sync_new_client(title: str) -> dict:
    clean = (title or "").strip()[:120] or "\u041d\u043e\u0432\u044b\u0439 \u0437\u0430\u043a\u0430\u0437\u0447\u0438\u043a (100 \u043c\u00b2)"
    prof = PortalComposerProfile.objects.create(customer_name=clean, domain_or_ip="127.0.0.1:8080")
    ctx = get_active_client()
    kp = build_house_finishing_kp(area_m2=ctx["area_m2"], client_name=clean, save_to_db=False)
    DocM = PurchaseRequest._meta.get_field("document").related_model
    doc = DocM.objects.order_by("-id").first()
    if doc:
        for r in kp["rows"]:
            PurchaseRequest.objects.get_or_create(
                document=doc,
                material_name=f"[#{prof.id} {clean[:28]}] {r['zone']}: {r['material']}"[:180],
                defaults={"required_qty": float(r["qty"]), "unit": r["unit"]}
            )
    KeyChangeAuditLog.objects.create(
        action="ACTIVE_CLIENT_SWITCHED",
        canonical_key=f"CLIENT-{prof.id}",
        old_alias=f"AREA_{ctx['area_m2']}M2",
        new_alias=clean[:60],
        scope="yozhik_bus"
    )
    return ctx
