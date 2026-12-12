import re
from storage_control.models import PurchaseRequest, ParsedPage

NODE_RX = re.compile(r"(?:\u0423\u0437\u0435\u043b|\u0421\u0435\u0447\u0435\u043d\u0438\u0435|\u0420\u0430\u0437\u0440\u0435\u0437)\s*[A-Za-z\u0410-\u042f0-9.-]+", re.I)

NODE_BLUEPRINTS = [
    {
        "code": "\u0423\u0437\u0435\u043b \u041f\u0420-1 / \u0414-4 (\u041f\u0440\u043e\u0451\u043c + \u041f\u0435\u0440\u0435\u043c\u044b\u0447\u043a\u0430 + \u0414\u0432\u0435\u0440\u044c EI60)",
        "section": "\u0421\u0435\u0447\u0435\u043d\u0438\u0435 1-1 (\u0410\u0420 / \u041a\u0416)",
        "keywords": ("\u0434\u0432\u0435\u0440", "\u0434-", "\u043f\u0435\u0440\u0435\u043c\u044b\u0447", "\u043f\u0440-", "\u0443\u0433\u043e\u043b\u043e\u043a"),
        "svg": """<svg width='320' height='150' viewBox='0 0 320 150'>
          <rect x='20' y='15' width='280' height='22' fill='#1e293b' stroke='#38bdf8' stroke-width='2'/>
          <text x='30' y='30' fill='#38bdf8' font-size='11'>1. \u041f\u0435\u0440\u0435\u043c\u044b\u0447\u043a\u0430 \u041f\u0420-16 / L70x5</text>
          <rect x='55' y='37' width='210' height='98' fill='#0f172a' stroke='#f59e0b' stroke-width='2.5'/>
          <text x='75' y='88' fill='#fbbf24' font-size='12'>2. \u0411\u043b\u043e\u043a \u0434\u0432\u0435\u0440\u043d\u043e\u0439 \u0414-4 EI60</text>
          <line x1='265' y1='60' x2='305' y2='60' stroke='#34d399' stroke-width='2'/>
          <text x='270' y='54' fill='#34d399' font-size='10'>3. \u0428\u0438\u043b\u044c\u0434\u0430 EI</text>
        </svg>""",
    },
    {
        "code": "\u0423\u0437\u0435\u043b \u0413\u0421 / \u041f\u042d100 (\u041f\u0440\u043e\u0445\u043e\u0434\u043a\u0430 \u0442\u0440\u0443\u0431\u044b \u0447\u0435\u0440\u0435\u0437 \u0441\u0442\u0435\u043d\u0443 / \u0442\u0440\u0430\u043d\u0448\u0435\u044e)",
        "section": "\u0421\u0435\u0447\u0435\u043d\u0438\u0435 2-2 (\u0412\u041a / \u042d\u0421 / \u041a\u0416)",
        "keywords": ("\u0442\u0440\u0443\u0431", "\u043f\u044d100", "\u043f\u043d\u0434", "\u0433\u0438\u043b\u044c\u0437", "\u0433\u0441", "\u043b\u0435\u043d\u0442"),
        "svg": """<svg width='320' height='150' viewBox='0 0 320 150'>
          <rect x='110' y='12' width='46' height='126' fill='#1e293b' stroke='#94a3b8' stroke-width='2'/>
          <rect x='95' y='52' width='76' height='46' fill='#0284c733' stroke='#38bdf8' stroke-width='2'/>
          <rect x='25' y='62' width='255' height='26' fill='#0f172a' stroke='#34d399' stroke-width='2.5'/>
          <line x1='25' y1='42' x2='280' y2='42' stroke='#fbbf24' stroke-width='2' stroke-dasharray='6,4'/>
          <text x='30' y='36' fill='#fbbf24' font-size='10'>1. \u041b\u0435\u043d\u0442\u0430 \u0441\u0438\u0433\u043d\u0430\u043b\u044c\u043d\u0430\u044f 150 \u043c\u043c</text>
          <text x='30' y='105' fill='#34d399' font-size='11'>2. \u0422\u0440\u0443\u0431\u0430 \u041f\u042d100 / \u041f\u041d\u0414 + \u0413\u0438\u043b\u044c\u0437\u0430 \u0413\u0421</text>
        </svg>""",
    },
    {
        "code": "\u0423\u0437\u0435\u043b \u041f\u0438\u0440\u043e\u0433\u0430 \u0441\u0442\u0435\u043d\u044b (\u0422\u0438\u043f\u044b 1-5 \u043f\u043e \u043b\u0438\u0441\u0442\u0443 12/31)",
        "section": "\u0421\u0435\u0447\u0435\u043d\u0438\u0435 3-3 (\u041e\u0442\u0434\u0435\u043b\u043a\u0430 \u0438 \u043a\u043b\u0430\u0434\u043a\u0430)",
        "keywords": ("\u0448\u0442\u0443\u043a\u0430\u0442\u0443\u0440", "\u043a\u0440\u0430\u0441\u043a", "\u0433\u043a\u043b", "\u043f\u0433\u043f", "\u0431\u043b\u043e\u043a", "\u0442\u0438\u043f"),
        "svg": """<svg width='320' height='150' viewBox='0 0 320 150'>
          <rect x='30' y='20' width='65' height='110' fill='#334155' stroke='#94a3b8'/>
          <rect x='95' y='20' width='45' height='110' fill='#0284c733' stroke='#38bdf8'/>
          <rect x='140' y='20' width='35' height='110' fill='#10b98133' stroke='#34d399'/>
          <text x='36' y='78' fill='#fff' font-size='10'>1. \u041e\u0441\u043d\u043e\u0432\u0430</text>
          <text x='185' y='55' fill='#38bdf8' font-size='11'>2. \u0428\u0442\u0443\u043a\u0430\u0442\u0443\u0440\u043a\u0430 / \u041c\u0438\u043d\u0432\u0430\u0442\u0430</text>
          <text x='185' y='85' fill='#34d399' font-size='11'>3. \u0424\u0438\u043d\u0438\u0448 / \u041e\u043a\u0440\u0430\u0441\u043a\u0430</text>
        </svg>""",
    },
]

def extract_and_render_nodes(doc) -> dict:
    items = list(PurchaseRequest.objects.filter(document=doc).order_by("id")) if doc else []
    pages = list(ParsedPage.objects.filter(document=doc).order_by("page_number")) if doc else []
    detected_refs = []
    for p in pages:
        for m in NODE_RX.findall(p.text or ""):
            ref = f"{m.strip()} (\u043b\u0438\u0441\u0442 {p.page_number})"
            if ref not in detected_refs:
                detected_refs.append(ref)
    nodes = []
    for bp in NODE_BLUEPRINTS:
        matched = [
            {"id": it.id, "name": it.material_name, "qty": float(it.required_qty or 0), "unit": it.unit or "\u0448\u0442."}
            for it in items
            if any(k in (it.material_name or "").lower() for k in bp["keywords"])
        ]
        nodes.append({**bp, "matched_items": matched[:8], "matched_count": len(matched)})
    return {
        "document_title": getattr(doc, "title", "Project-RD"),
        "detected_sheet_nodes": detected_refs[:16],
        "nodes": nodes,
    }
