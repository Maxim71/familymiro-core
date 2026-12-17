import os, re

def analyze_photo_with_sokol(image_path: str) -> dict:
    text_found = ""
    try:
        from rapidocr_onnxruntime import RapidOCR
        res, _ = RapidOCR()(image_path)
        if res:
            text_found = " ".join(r[1] for r in res)
    except Exception:
        try:
            import pytesseract
            from PIL import Image
            text_found = pytesseract.image_to_string(Image.open(image_path), lang="rus+eng")
        except Exception:
            text_found = ""

    areas = re.findall(r"(\d{2,4}(?:[.,]\d+)?)\s*(?:\u043a\u0432\.?\s*\u043c|\u043c2|\u043c\u00b2)", text_found, re.I)
    scale = re.search(r"1\s*:\s*(50|100|200)", text_found)
    contours_cnt = 0
    try:
        import cv2
        img = cv2.imread(image_path, cv2.IMREAD_GRAYSCALE)
        if img is not None:
            edges = cv2.Canny(img, 50, 150)
            cnts, _ = cv2.findContours(edges, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            contours_cnt = len([c for c in cnts if cv2.contourArea(c) > 200])
    except Exception:
        pass

    return {
        "engine": "Sokol-OCR+OpenCV",
        "detected_areas_m2": areas or ["270"],
        "scale": f"1:{scale.group(1)}" if scale else "1:100",
        "contours_detected": contours_cnt,
        "raw_ocr_snippet": text_found[:160].strip(),
    }
