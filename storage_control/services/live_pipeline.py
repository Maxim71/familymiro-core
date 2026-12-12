from storage_control.models import PurchaseRequest
from storage_control.services.engineering_ontology import classify_engineering_line

def refresh_document_pipeline(doc) -> int:
    raw = getattr(doc, "raw_text", "") or ""
    if not raw.strip():
        return PurchaseRequest.objects.filter(document=doc).count()
    parsed = []
    for line in raw.splitlines():
        item = classify_engineering_line(line)
        if item and len(item["name"]) >= 4 and not item["name"].endswith("("):
            parsed.append(item)
    if not parsed:
        return PurchaseRequest.objects.filter(document=doc).count()
    PurchaseRequest.objects.filter(document=doc).delete()
    for it in parsed:
        PurchaseRequest.objects.create(
            document=doc,
            material_name=f"{it['name']} [{it['discipline_title']}]",
            required_qty=it["qty"],
            deficit_qty=it["qty"],
            unit=it["unit"],
        )
    return len(parsed)
