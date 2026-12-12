import re
from storage_control.models import PurchaseRequest
from storage_control.services.cascade_cube_engine import cascade_classify_and_rerank

def reconcile_ttn_lines(doc, raw_ttn: str) -> list[dict]:
    items = list(PurchaseRequest.objects.filter(document=doc).order_by("id")) if doc else []
    candidates = [
        {"id": it.id, "name": it.material_name, "plan_qty": float(it.required_qty or 0), "unit": it.unit or "\u0448\u0442."}
        for it in items
    ]
    results = []
    for raw in (raw_ttn or "").splitlines():
        line = " ".join(raw.split()).strip()
        if not line:
            continue
        clean = re.sub(r"\b\d{3,4}\s*[x\u0445\*]\s*\d{3,4}\b", " ", line)
        nums = [float(x.replace(",", ".")) for x in re.findall(r"(?<![\d.,-])(\d+(?:[.,]\d+)?)(?![\d.,-])", clean)]
        ttn_qty = nums[-1] if nums else 1.0
        ranked_info = cascade_classify_and_rerank(line, candidates=candidates)
        top = ranked_info["reranked"][0] if ranked_info["reranked"] else None
        if top and top["rerank_score"] >= 0.15:
            delta = round(ttn_qty - top["plan_qty"], 2)
            status = "OK" if delta == 0 else ("\u041f\u0435\u0440\u0435\u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0430" if delta > 0 else "\u041d\u0435\u0434\u043e\u0432\u043e\u0437")
            results.append({
                "ttn_line": line,
                "ttn_qty": ttn_qty,
                "matched_name": top["name"],
                "plan_qty": top["plan_qty"],
                "delta": delta,
                "score": top["rerank_score"],
                "coarse": ranked_info["coarse_type"],
                "status": status,
            })
        else:
            results.append({
                "ttn_line": line,
                "ttn_qty": ttn_qty,
                "matched_name": "\u041d\u0415 \u041d\u0410\u0419\u0414\u0415\u041d\u041e \u0412 \u041f\u0420\u041e\u0415\u041a\u0422\u0415 (\u041f\u0415\u0420\u0415\u0421\u041e\u0420\u0422)",
                "plan_qty": 0.0,
                "delta": ttn_qty,
                "score": 0.0,
                "coarse": ranked_info["coarse_type"],
                "status": "\u0421\u0422\u041e\u041f: \u041f\u0435\u0440\u0435\u0441\u043e\u0440\u0442",
            })
    return results
