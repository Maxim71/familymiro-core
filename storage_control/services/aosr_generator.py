from datetime import date
from storage_control.models import PurchaseRequest
from storage_control.services.jsonld_finishing_processor import build_finishing_jsonld_package
from storage_control.services.cascade_cube_engine import CUBE_FACES

def build_aosr_acts_for_document(doc) -> list[dict]:
    items = list(PurchaseRequest.objects.filter(document=doc).order_by("id")) if doc else []
    acts = []
    today = date.today().strftime("%d.%m.%Y")
    for idx, it in enumerate(items[:20], start=1):
        plan_q = float(it.required_qty or 0)
        fact_q = float(getattr(it, "fact_qty", None) if getattr(it, "fact_qty", None) is not None else plan_q)
        ok = (fact_q == plan_q)
        acts.append({
            "act_number": f"\u0410\u041e\u0421\u0420-{getattr(doc, 'id', 0)}/{idx:02d}",
            "date": today,
            "work_name": it.material_name,
            "plan_qty": plan_q,
            "fact_qty": fact_q,
            "unit": it.unit or "\u0448\u0442.",
            "normative": "\u0421\u041f 71.13330.2017 / \u0413\u041e\u0421\u0422 \u0420\u0424",
            "status": "\u0420\u0410\u0417\u0420\u0415\u0428\u0415\u041d\u041e (\u0421\u043e\u043e\u0442\u0432\u0435\u0442\u0441\u0442\u0432\u0443\u0435\u0442 \u043f\u0440\u043e\u0435\u043a\u0442\u0443)" if ok else "\u0422\u0420\u0415\u0411\u0423\u0415\u0422 \u0420\u0415\u0412\u0418\u0417\u0418\u0418 \u041f\u0422\u041e",
            "is_ok": ok,
        })
    return acts

def build_full_cube_api_payload(doc) -> dict:
    pkg = build_finishing_jsonld_package(doc)
    acts = build_aosr_acts_for_document(doc)
    return {
        "@context": pkg["@context"],
        "@type": "fm:TransparentCubeContainer",
        "license": "MIT",
        "documentId": getattr(doc, "id", None),
        "faces": CUBE_FACES,
        "package": pkg,
        "aosrSummary": {"totalActs": len(acts), "approved": sum(1 for a in acts if a["is_ok"])},
    }
