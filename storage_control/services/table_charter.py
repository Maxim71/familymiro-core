import re

DOOR_RX = r"(?:\u0414\u0422-\d+[\u0430-\u044f\u0410-\u042f0-9.-]*|\u0414-\d+[\u0430-\u044f\u0410-\u042fa-zA-Z0-9.-]*|\u0414\u0443\u0441\d*|\u0414\d{2,3}[\u0430-\u044f\u0410-\u042f0-9.-]*)"

def extract_doors_by_charter(doc_or_text):
    if isinstance(doc_or_text, str):
        text = doc_or_text
    else:
        parts = [getattr(doc_or_text, "raw_text", "") or ""]
        if hasattr(doc_or_text, "pages"):
            parts.extend(p.text or "" for p in doc_or_text.pages.all())
        text = "\n".join(parts)
    blocks = re.split(rf"(?m)(?=^\s*{DOOR_RX})", text)
    rows = []
    for b in blocks:
        b = b.strip()
        m_mark = re.match(rf"^({DOOR_RX})", b)
        if not m_mark:
            continue
        mark = m_mark.group(1)
        clean_b = re.sub(r"\b\d{3,4}\s*[x\u0445\*]\s*\d{3,4}[\u0430-\u044f\u0410-\u042f]*\b", " ", b)
        clean_b = re.sub(r"\b\d{5}-\d{4}\b", " ", clean_b)
        clean_b = re.sub(r"\bEI\s*\d+\b", " ", clean_b, flags=re.I)
        nums = [int(x) for x in re.findall(r"(?<![\d.,-])(\d{1,3})(?![\d.,-])", clean_b)]
        qty = next((n for n in reversed(nums) if 1 <= n <= 200), 1)
        rows.append({"mark": mark, "name": b.splitlines()[0].strip()[:160], "qty": float(qty), "unit": "\u0448\u0442."})
    return rows, sum(r["qty"] for r in rows)
