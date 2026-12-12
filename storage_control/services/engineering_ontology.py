import re

DISCIPLINES = [
    ("doors_windows", ("\u0434-", "\u0434\u0443\u0441", "\u043e-", "\u0432-", "\u043b\u044e\u043a", "\u0434\u0432\u0435\u0440", "\u043e\u043a\u043d\u043e"), "\u0414\u0432\u0435\u0440\u0438 \u0438 \u043e\u043a\u043d\u0430", 3),
    ("masonry_lintels", ("\u043f\u0440-", "\u043f\u0435\u0440\u0435\u043c\u044b\u0447", "\u043a\u0438\u0440\u043f\u0438\u0447", "\u0431\u043b\u043e\u043a", "\u0433\u0430\u0437\u043e\u0431\u0435\u0442\u043e\u043d"), "\u041a\u043b\u0430\u0434\u043a\u0430 \u0438 \u043f\u0435\u0440\u0435\u043c\u044b\u0447\u043a\u0438", 1),
    ("structural_sleeves", ("\u0433\u0441", "\u0433\u0438\u043b\u044c\u0437", "\u0443\u0433\u043e\u043b\u043e\u043a", "\u043f\u043e\u043b\u043e\u0441\u0430", "\u0448\u0432\u0435\u043b\u043b\u0435\u0440", "\u0430\u0440\u043c\u0430\u0442\u0443\u0440"), "\u041a\u043e\u043d\u0441\u0442\u0440\u0443\u043a\u0442\u0438\u0432 \u0438 \u043c\u0435\u0442\u0430\u043b\u043b", 1),
    ("finishing", ("\u0448\u0442\u0443\u043a\u0430\u0442\u0443\u0440", "\u0448\u043f\u0430\u0442\u043b\u0435\u0432", "\u043a\u0440\u0430\u0441\u043a", "\u043f\u043b\u0438\u0442\u043a", "\u0441\u0442\u044f\u0436\u043a", "\u0433\u043a\u043b"), "\u041e\u0442\u0434\u0435\u043b\u043a\u0430", 2),
]

MARK_RX = re.compile(r"^\s*(?:\u0414-\d+[\u0430-\u044f\u0410-\u042fa-zA-Z0-9.-]*|\u0414\u0443\u0441\d*|\u041e-\d+[\u0430-\u044f\u0410-\u042f0-9.-]*|\u041f\u0420-\d+[\u0430-\u044f\u0410-\u042f0-9.-]*|\u0413\u0421\d+|\u0423\u0413-?\d+|[\u0410-\u042fA-Z]{1,4}-?\d+(?:\.\d+)?)\b")

NOISE_STARTS = (
    "\u0447\u0430\u0441\u0442\u0438 \u0441\u0442\u0435\u043a\u043b\u043e\u043f\u0430\u043a\u0435\u0442\u0430",
    "\u0446\u0435\u043d\u0442\u0440\u0430\u043b\u044c\u043d\u043e\u0439 \u0447\u0430\u0441\u0442\u0438",
    "\u0434\u0432\u0443\u043c\u044f \u0437\u0430\u043c\u043a\u0430\u043c\u0438",
    "\u0434\u043e\u0432\u043e\u0434\u0447\u0438\u043a\u043e\u043c",
    "\u043f\u043e\u0440\u043e\u0433\u043e\u043c \u043d\u0435 \u0431\u043e\u043b\u044c\u0448\u0435",
    "\u043f\u0440\u0438\u043d\u0438\u043c\u0430\u0435\u0442\u0441\u044f \u0441\u043e\u0433\u043b\u0430\u0441\u043d\u043e",
)

def classify_engineering_line(raw_line: str) -> dict | None:
    line = " ".join((raw_line or "").split()).strip()
    if not line:
        return None
    low = line.lower()
    if any(low.startswith(p) for p in NOISE_STARTS):
        return None
    if re.match(r"^[\u0430-\u044f\u0451a-z,;:]", low) and not MARK_RX.match(line):
        return None
    m_mark = MARK_RX.match(line)
    mark = m_mark.group(0).strip() if m_mark else ""
    body = line[len(mark):] if mark else line
    body = re.sub(r"\b\u0413\u041e\u0421\u0422\s*[\u0420P]?\s*\d+(?:[-.]\d+)*\b", " ", body, flags=re.I)
    body = re.sub(r"\b\d{3,4}\s*[x\u0445\*]\s*\d{3,4}[\u0430-\u044f\u0410-\u042f]*\b", " ", body)
    body = re.sub(r"\b\d{3,4}\s*[x\u0445]\b", " ", body)
    body = re.sub(r"\bEI\s*\d+\b", " ", body, flags=re.I)
    body = re.sub(r"\bR0[,\.]?\u043f\u0440\s*[><=]\s*\d+(?:[.,]\d+)?", " ", body, flags=re.I)
    nums = [float(x.replace(",", ".")) for x in re.findall(r"(?<![\d.,-])(\d+(?:[.,]\d+)?)(?![\d.,-])", body)]
    if not nums:
        return None
    qty = nums[-1]
    unit = "\u043c2" if ("\u043c2" in low or "\u043c\u00b2" in low) else ("\u043c3" if ("\u043c3" in low or "\u043c\u00b3" in low) else ("\u043a\u0433" if " \u043a\u0433" in low else "\u0448\u0442."))
    disc_code, disc_title, stage = "general", "\u041e\u0431\u0449\u0435\u0441\u0442\u0440\u043e\u0439", 2
    for code, kws, title, st in DISCIPLINES:
        if any(k in low for k in kws):
            disc_code, disc_title, stage = code, title, st
            break
    return {"mark": mark, "name": line[:180], "qty": qty, "unit": unit, "discipline": disc_code, "discipline_title": disc_title, "stage": stage}
