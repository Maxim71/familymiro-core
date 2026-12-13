import json, os, glob
from storage_control.models import PurchaseRequest, ParsedPage

def _crop_and_locate_pdf_fragment(doc, query_word: str, item_id: int) -> tuple[str, int, int]:
    did = getattr(doc, "id", 80) if doc else 80
    out_dir = os.path.join("media", "turtle_cuts", f"doc_{did}")
    os.makedirs(out_dir, exist_ok=True)
    out_png = os.path.join(out_dir, f"cut_item_{item_id}.png")

    page_num = 1
    if doc and query_word:
        pp_fields = {f.name for f in ParsedPage._meta.fields}
        txt_field = next((f for f in ("text", "raw_text", "content", "extracted_text") if f in pp_fields), "")
        if txt_field:
            hit = ParsedPage.objects.filter(document=doc, **{f"{txt_field}__icontains": query_word}).order_by("page_number").first()
            if hit:
                page_num = max(1, int(getattr(hit, "page_number", 1) or 1))

    pdf_path = ""
    if doc:
        for fn in ("file", "pdf_file", "document_file", "uploaded_file"):
            fobj = getattr(doc, fn, None)
            if fobj and getattr(fobj, "path", "") and os.path.exists(fobj.path):
                pdf_path = fobj.path
                break
    if not pdf_path:
        pdfs = sorted(glob.glob("media/**/*.pdf", recursive=True), key=os.path.getmtime, reverse=True)
        if pdfs:
            pdf_path = pdfs[0]
    if not pdf_path:
        return "", 50, 35

    fx, fy = 50, 35
    try:
        import pypdfium2 as pdfium
        pdf = pdfium.PdfDocument(pdf_path)
        idx = min(page_num - 1, len(pdf) - 1)
        page = pdf[idx]
        pw, ph = page.get_size()
        # Locate exact (x%, y%) of parsed position on the PDF page
        if query_word:
            tp = page.get_textpage()
            searcher = tp.search(query_word, match_case=False, match_whole_word=False)
            first_hit = searcher.get_next()
            if first_hit:
                char_idx, _ = first_hit
                l, b, r, t = tp.get_charbox(char_idx)
                cx = ((l + r) / 2.0) / max(pw, 1)
                cy = 1.0 - (((b + t) / 2.0) / max(ph, 1))
                # Map into cropped region [0.04..0.96] x [0.10..0.72]
                fx = max(12, min(88, int(((cx - 0.04) / 0.92) * 100)))
                fy = max(12, min(88, int(((cy - 0.10) / 0.62) * 100)))
        if not (os.path.exists(out_png) and os.path.getsize(out_png) > 1024):
            pil_img = page.render(scale=2.2).to_pil()
            w, h = pil_img.size
            pil_img.crop((int(w * 0.04), int(h * 0.10), int(w * 0.96), int(h * 0.72))).save(out_png, format="PNG")
        return f"/{out_png.replace(os.sep, '/')}", fx, fy
    except Exception:
        return "", 50, 35

def build_lean_cold_gaze_data(item_id: int = 0, name_q: str = "") -> dict:
    it = PurchaseRequest.objects.filter(id=item_id).first() if item_id else None
    if not it and name_q:
        it = PurchaseRequest.objects.filter(material_name__icontains=name_q[:26]).first()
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
        "human_name": f"\u0418\u0437\u0434\u0435\u043b\u0438\u0435 / \u0443\u0437\u0435\u043b \u0420\u0414: {raw_name[:38]}",
        "specs": "\u0413\u0430\u0431\u0430\u0440\u0438\u0442\u044b \u0438 \u0441\u0435\u0447\u0435\u043d\u0438\u0435: \u043f\u043e \u043b\u0438\u0441\u0442\u0443 \u0441\u043f\u0435\u0446\u0438\u0444\u0438\u043a\u0430\u0446\u0438\u0438 \u0420\u0414 (\u0421\u041f 76.13330)",
        "weight_handling": "\u0412\u0435\u0441 1 \u043c\u0435\u0441\u0442\u0430: \u043f\u043e \u0423\u041f\u0414 (\u0440\u0443\u0447\u043d\u0430\u044f / \u0440\u043e\u0445\u043b\u044f)",
        "ip_class": "\u0421\u0442\u0435\u043f\u0435\u043d\u044c \u0437\u0430\u0449\u0438\u0442\u044b: \u043f\u043e \u0437\u0430\u0432\u043e\u0434\u0441\u043a\u043e\u0439 \u043c\u0430\u0440\u043a\u0438\u0440\u043e\u0432\u043a\u0435",
        "checklist": [
            "1. \u0421\u0432\u0435\u0440\u0438\u0442\u044c \u0430\u0440\u0442\u0438\u043a\u0443\u043b \u0438 \u043a\u043e\u043b\u0438\u0447\u0435\u0441\u0442\u0432\u043e \u043d\u0430 \u0443\u043f\u0430\u043a\u043e\u0432\u043a\u0435 \u0441 \u0422\u0422\u041d / \u0423\u041f\u0414",
            "2. \u041f\u0440\u043e\u0432\u0435\u0440\u0438\u0442\u044c \u0446\u0435\u043b\u043e\u0441\u0442\u043d\u043e\u0441\u0442\u044c \u043f\u043e\u043a\u0440\u044b\u0442\u0438\u044f \u0438 \u043a\u043e\u043c\u043f\u043b\u0435\u043a\u0442\u043d\u043e\u0441\u0442\u044c \u043a\u0440\u0435\u043f\u0435\u0436\u0430",
            "3. \u041f\u0440\u043e\u0432\u0435\u0440\u0438\u0442\u044c \u043f\u0430\u0441\u043f\u043e\u0440\u0442 \u043a\u0430\u0447\u0435\u0441\u0442\u0432\u0430 \u0438 \u0441\u0435\u0440\u0442\u0438\u0444\u0438\u043a\u0430\u0442 \u0441\u043e\u043e\u0442\u0432\u0435\u0442\u0441\u0442\u0432\u0438\u044f"
        ],
        "criticality": "\u0412\u0425\u041e\u0414\u041d\u041e\u0419 \u041a\u041e\u041d\u0422\u0420\u041e\u041b\u042c: \u041f\u0430\u0441\u043f\u043e\u0440\u0442 \u043a\u0430\u0447\u0435\u0441\u0442\u0432\u0430 \u043e\u0431\u044f\u0437ателе\u043d \u043f\u0435\u0440\u0435\u0434 \u043c\u043e\u043d\u0442а\u0436о\u043c"
    })
    first_word = raw_name.split()[0] if raw_name.split() else ""
    png_url, fx, fy = _crop_and_locate_pdf_fragment(doc, first_word, getattr(it, "id", 1))
    is_deficit = float(getattr(it, "deficit_qty", 0) or 0) > 0
    return {
        "item_id": getattr(it, "id", 1), "raw_code": raw_name, "qty": qty, "unit": unit,
        "block1_decode": {"human_name": prof["human_name"], "specs": prof["specs"], "weight_handling": prof["weight_handling"], "ip_class": prof["ip_class"]},
        "block2_cut": {"png_url": png_url, "has_real_png": bool(png_url), "focus_x": fx, "focus_y": fy},
        "block3_checklist": prof["checklist"],
        "block4_criticality": {"text": prof["criticality"], "deadline_hint": "\u0421\u0440\u043e\u043a \u043f\u043e\u0441\u0442\u0430\u0432\u043a\u0438: \u043f\u043e \u0433\u0440\u0430\u0444\u0438\u043a\u0443 \u0413\u041f\u0420" if is_deficit else "\u041d\u0430 \u0441\u043a\u043b\u0430\u0434\u0435"},
    }
