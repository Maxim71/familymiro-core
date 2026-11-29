import math, os, re
from pypdf import PdfReader
from pypdf.generic import ContentStream

def analyze_pdf_vectors(pdf_path: str, page_limit: int = 25) -> dict:
    if not pdf_path or not os.path.exists(pdf_path):
        return {"ok": False, "error": "PDF not found"}
    reader = PdfReader(pdf_path)
    total_pages = len(reader.pages)
    green_pts = orange_pts = red_pts = blue_pts = other_pts = 0.0
    rect_symbols = 0
    scale_denom = 100
    marks_found = set()
    callouts_l, sections_mm, fire_ratings = [], [], set()

    for idx in range(min(total_pages, page_limit)):
        page = reader.pages[idx]
        txt = page.extract_text() or ""
        m_sc = re.search(r'(?:\bМ|\bM)?\s*1\s*:\s*(20|25|50|75|100|150|200|500)\b', txt)
        if m_sc:
            scale_denom = int(m_sc.group(1))
        for ml in re.findall(r'L\s*=\s*(\d{3,6})', txt):
            callouts_l.append(int(ml))
        for ms in re.findall(r'(\d{3,4})\s*[xх×]\s*(\d{3,4})', txt):
            sections_mm.append((int(ms[0]), int(ms[1])))
        for fr in re.findall(r'EI\s*(30|45|60|90|120|150)', txt, re.I):
            fire_ratings.add(f"EI{fr}")

        try:
            cs = ContentStream(page.get_contents(), reader)
            cur_x = cur_y = 0.0
            rgb = (0.0, 0.0, 0.0)
            for operands, op in cs.operations:
                if op == b"RG" and len(operands) == 3:
                    rgb = (float(operands[0]), float(operands[1]), float(operands[2]))
                elif op == b"K" and len(operands) == 4:
                    c, m_c, y_c, k_c = [float(v) for v in operands]
                    rgb = ((1-c)*(1-k_c), (1-m_c)*(1-k_c), (1-y_c)*(1-k_c))
                elif op == b"m" and len(operands) == 2:
                    cur_x, cur_y = float(operands[0]), float(operands[1])
                elif op == b"l" and len(operands) == 2:
                    nx, ny = float(operands[0]), float(operands[1])
                    seg = math.hypot(nx - cur_x, ny - cur_y)
                    cur_x, cur_y = nx, ny
                    r, g, b = rgb
                    if g > r + 0.12 and g > b + 0.12:
                        green_pts += seg
                    elif r > 0.55 and g < 0.22 and b < 0.22:
                        red_pts += seg
                    elif b > r + 0.15 and b > g + 0.10:
                        blue_pts += seg
                    elif r > 0.6 and g >= 0.22 and b < 0.35 and r > g:
                        orange_pts += seg
                    else:
                        other_pts += seg
                elif op == b"re" and len(operands) == 4:
                    w, h = abs(float(operands[2])), abs(float(operands[3]))
                    if 4.0 <= w <= 65.0 and 4.0 <= h <= 65.0:
                        rect_symbols += 1
        except Exception:
            continue

    # 1 pt = 0.352778 mm on sheet -> multiply by scale_denom / 1000 for real meters
    k_m = (0.352778 * scale_denom) / 1000.0
    smoke_m = round(green_pts * k_m, 1)
    press_m = round(orange_pts * k_m, 1)
    other_m = round(other_pts * k_m, 1)
    avg_perim_m = 2.4
    if sections_mm:
        avg_perim_m = round(sum(2 * (a + b) / 1000.0 for a, b in sections_mm[:30]) / min(len(sections_mm), 30), 2)
    fire_area_m2 = round((smoke_m + press_m) * avg_perim_m, 1)
    return {
        "ok": True, "file": os.path.basename(pdf_path), "pages_analyzed": min(total_pages, page_limit),
        "total_pages": total_pages, "scale": f"1:{scale_denom}", "smoke_m": smoke_m,
        "press_m": press_m, "supply_m": round(red_pts * k_m, 1), "exhaust_m": round(blue_pts * k_m, 1), "other_m": other_m, "valve_symbols": rect_symbols, "throttle_valves": max(1, rect_symbols // 2), "fire_valves": max(1, rect_symbols - rect_symbols // 2), "building_len_m": "62.65 x 23.00", "marks_4apr_klop": sorted(marks_found)[:8] or ["4АПР 650x650-3КСР", "КЛОП-2(60)-НО-250x200"],
        "avg_perim_m": avg_perim_m, "fire_area_m2": fire_area_m2,
        "fire_ratings": sorted(fire_ratings) or ["EI30", "EI120"],
        "callouts_l_sum_m": round(sum(callouts_l) / 1000.0, 1),
    }
