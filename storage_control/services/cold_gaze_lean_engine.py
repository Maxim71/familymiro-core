import json, os
from storage_control.models import PurchaseRequest, ParsedPage

def _crop_real_pdf_fragment(doc, query_word: str, item_id: int) -> str:
    if not doc:
        return ""
    out_dir = os.path.join("media", "turtle_cuts", f"doc_{doc.id}")
    os.makedirs(out_dir, exist_ok=True)
    out_png = os.path.join(out_dir, f"cut_item_{item_id}.png")
    if os.path.exists(out_png) and os.path.getsize(out_png) > 1024:
        return f"/{out_png.replace(os.sep, '/')}"
    page_num = 1
    if query_word:
        hit = ParsedPage.objects.filter(document=doc, text__icontains=query_word).order_by("page_number").first()
        if hit:
            page_num = max(1, int(hit.page_number or 1))
    pdf_path = getattr(getattr(doc, "file", None), "path", "") or ""
    if not pdf_path or not os.path.exists(pdf_path):
        return ""
    try:
        import pypdfium2 as pdfium
        pdf = pdfium.PdfDocument(pdf_path)
        idx = min(page_num - 1, len(pdf) - 1)
        pil_img = pdf[idx].render(scale=2.0).to_pil()
        w, h = pil_img.size
        pil_img.crop((int(w * 0.05), int(h * 0.12), int(w * 0.95), int(h * 0.68))).save(out_png, format="PNG")
        return f"/{out_png.replace(os.sep, '/')}"
    except Exception:
        return ""

def build_lean_cold_gaze_data(item_id: int = 0, name_q: str = "") -> dict:
    it = PurchaseRequest.objects.filter(id=item_id).first() if item_id else None
    if not it and name_q:
        it = PurchaseRequest.objects.filter(material_name__icontains=name_q[:28]).first()
    if not it:
        it = PurchaseRequest.objects.order_by("-id").first()
    raw_name = (getattr(it, "material_name", "") or name_q or "Item").strip()
    qty = float(getattr(it, "required_qty", 0) or 0)
    unit = getattr(it, "unit", "") or "\u0448\u0442."
    doc = getattr(it, "document", None)
    cfg_path = os.path.join("config", "fm_ontology.json")
    profiles = json.load(open(cfg_path, encoding="utf-8")).get("equipment_profiles", []) if os.path.exists(cfg_path) else []
    low = raw_name.lower()
    prof = next((p for p in profiles if any(k in low for k in p.get("keys", []))), {
        "human_name": f"\u0418\u0437\u0434\u0435\u043b\u0438\u0435 \u0420\u0414 ({raw_name[:32]})",
        "specs": "\u0413\u0430\u0431\u0430\u0440\u0438\u0442\u044b: \u043f\u043e \u0441\u043f\u0435\u0446\u0438\u0444\u0438\u043a\u0430\u0446\u0438\u0438 \u0420\u0414",
        "weight_handling": "\u0412\u0435\u0441 1 \u043c\u0435\u0441\u0442\u0430: \u043f\u043e \u0423\u041f\u0414",
        "ip_class": "\u0421\u0442\u0435\u043f\u0435\u043d\u044c \u0437\u0430\u0449\u0438\u0442\u044b: \u043f\u043e \u043c\u0430\u0440\u043a\u0438\u0440\u043e\u0432\u043a\u0435",
        "checklist": ["1. \u0421\u0432\u0435\u0440\u0438\u0442\u044c \u043c\u0430\u0440\u043a\u0443 \u0438 \u043a\u043e\u043b-\u0432\u043e \u0441 \u0422\u0422\u041d", "2. \u041f\u0440\u043e\u0432\u0435\u0440\u0438\u0442\u044c \u0446\u0435\u043b\u043e\u0441\u0442\u043d\u043e\u0441\u0442\u044c", "3. \u041f\u0440\u043e\u0432\u0435\u0440\u0438\u0442\u044c \u043f\u0430\u0441\u043f\u043e\u0440\u0442 \u043a\u0430\u0447\u0435\u0441\u0442\u0432\u0430"],
        "criticality": "\u0412\u0425\u041e\u0414\u041d\u041e\u0419 \u041a\u041e\u041d\u0422\u0420\u041e\u041b\u042c: \u041f\u0430\u0441\u043f\u043e\u0440\u0442 \u043f\u0435\u0440\u0435\u0434 \u043c\u043e\u043dтажом"
    })
    first_word = raw_name.split()[0] if raw_name.split() else ""
    png_url = _crop_real_pdf_fragment(doc, first_word, getattr(it, "id", 1))
    is_deficit = float(getattr(it, "deficit_qty", 0) or 0) > 0
    return {
        "item_id": getattr(it, "id", 1), "raw_code": raw_name, "qty": qty, "unit": unit,
        "block1_decode": {"human_name": prof["human_name"], "specs": prof["specs"], "weight_handling": prof["weight_handling"], "ip_class": prof["ip_class"]},
        "block2_cut": {"png_url": png_url, "has_real_png": bool(png_url)},
        "block3_checklist": prof["checklist"],
        "block4_criticality": {"text": prof["criticality"], "deadline_hint": "\u0421\u0440\u043e\u043a \u043f\u043e\u0441\u0442а\u0432\u043a\u0438: \u043f\u043e \u0433\u0440\u0430\u0444\u0438\u043a\u0443 \u0413\u041f\u0420" if is_deficit else "\u041d\u0430 с\u043a\u043b\u0430\u0434\u0435"},
    }
