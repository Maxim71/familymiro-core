from storage_control.services.calibration_loader import get_calibration
import re
from pathlib import Path

PRIORITY_WORDS = (
    "спецификац",
    "ведомост",
    "перемыч",
    "арматур",
    "лестниц",
    "бетон",
    "итого",
    "маркировочн",
    "отм.",
)

def auto_read_pdf_adaptive(abs_path: Path, ocr_fn=None) -> tuple[list[str], dict]:
    lines: list[str] = []
    total_pages = 0
    raw_pages: list[tuple[int, str]] = []

    try:
        from pypdf import PdfReader
        reader = PdfReader(str(abs_path))
        total_pages = len(reader.pages)
        for idx, page in enumerate(reader.pages, start=1):
            txt = (page.extract_text() or "").strip()
            raw_pages.append((idx, txt))
    except Exception:
        pass

    if total_pages <= 5:
        mode = "small_full_all_pages"
        selected = raw_pages
        ocr_cap = 5
    elif total_pages < get_calibration()["large_pdf_threshold_pages"]:
        mode = "medium_smart_ocr"
        selected = raw_pages
        ocr_cap = 8
    else:
        mode = "large_volume_priority_index"
        scored = []
        for idx, txt in raw_pages:
            low = txt.lower()
            score = sum(2 for w in PRIORITY_WORDS if w in low)
            if idx <= 3:
                score += 3
            scored.append((score, idx, txt))
        scored.sort(key=lambda x: (-x[0], x[1]))
        selected = [(idx, txt) for _, idx, txt in sorted(scored[:24], key=lambda x: x[1])]
        ocr_cap = 6

    ocr_used = 0
    for idx, txt in selected:
        if len(txt) >= get_calibration()["ocr_min_text_chars"]:
            lines.extend(ln.strip() for ln in txt.splitlines() if ln.strip())
        elif ocr_fn and ocr_used < ocr_cap:
            try:
                import pypdfium2 as pdfium
                pdf = pdfium.PdfDocument(str(abs_path))
                if idx - 1 < len(pdf):
                    pil_img = pdf[idx - 1].render(scale=float(get_calibration()["ocr_dpi_scale"])).to_pil()
                    ocr_txt, _ = ocr_fn(pil_img)
                    if ocr_txt:
                        lines.extend(ln.strip() for ln in re.split(r"[\r\n]+", ocr_txt) if ln.strip())
                    ocr_used += 1
            except Exception:
                pass

    blob = " ".join(lines)
    lintels = sorted(set(re.findall(r"\b(?:ПР|ПБ|ПП|ПГ)\s*-\s*\d+(?:[.\-]\d+)*\b", blob.upper())))
    levels = sorted(set(re.findall(r"[+\-]\d{1,2}\.\d{3}", blob)))
    for mk in lintels[:30]:
        lines.append(f"Перемычка {mk} [из файла]")
    for lv in levels[:10]:
        lines.append(f"Отметка {lv} [из файла]")

    return lines, {
        "total_pages": total_pages,
        "processed_pages": len(selected),
        "ocr_pages": ocr_used,
        "strategy": mode,
        "lintels_found": len(lintels),
        "levels_found": levels[:6],
    }
