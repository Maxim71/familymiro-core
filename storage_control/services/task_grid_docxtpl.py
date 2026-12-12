import io
from datetime import date, timedelta
from storage_control.models import PurchaseRequest
from storage_control.services.engineering_ontology import classify_engineering_line

STAGE_SLA = {
    1: {"priority": "CRITICAL", "days": 3},
    2: {"priority": "HIGH", "days": 7},
    3: {"priority": "HIGH", "days": 10},
    4: {"priority": "NORMAL", "days": 14},
}

def build_json_task_grid(doc, base_date: date | None = None) -> dict:
    start = base_date or date.today()
    items = list(PurchaseRequest.objects.filter(document=doc).order_by("id")) if doc else []
    tasks = []
    clean_items = [it for it in items if len((it.material_name or "").strip()) >= 12 and not (it.material_name or "").strip()[0].islower()]
    for idx, it in enumerate(clean_items[:40], start=1):
        parsed = classify_engineering_line(it.material_name) or {"stage": 2, "discipline_title": "\u041e\u0431\u0449\u0435\u0441\u0442\u0440\u043e\u0439"}
        st = parsed["stage"]
        sla = STAGE_SLA.get(st, STAGE_SLA[2])
        dl = (start + timedelta(days=sla["days"])).isoformat()
        tasks.append({
            "@id": f"urn:fm:task:{getattr(doc, 'id', 0)}:{idx:03d}",
            "@type": "fm:Task",
            "task_id": f"TSK-{getattr(doc, 'id', 0)}-{idx:03d}",
            "name": it.material_name,
            "discipline": parsed["discipline_title"],
            "qty": float(it.required_qty or 0),
            "unit": it.unit or "\u0448\u0442.",
            "stage": st,
            "priority": sla["priority"],
            "fm:priority": sla["priority"],
            "deadline": dl,
            "fm:deadline": dl,
            "fm:Label": f"[{sla['priority']}] {it.material_name[:42]}",
            "fm:Reason": f"\u042d\u0442\u0430\u043f {st} ({parsed['discipline_title']}): \u043a\u043e\u043d\u0442\u0440\u043e\u043b\u044c \u043f\u0440\u0438\u0451\u043c\u043a\u0438 \u0438 \u043f\u043e\u0434\u0433\u043e\u0442\u043e\u0432\u043a\u0430 \u0410\u041e\u0421\u0420 \u0434\u043e {dl}",
            "fm:dependsOn": f"urn:fm:fact:intake:{it.id}",
        })
    prio_order = {"CRITICAL": 0, "HIGH": 1, "NORMAL": 2}
    tasks.sort(key=lambda t: (prio_order.get(t["priority"], 9), t["deadline"]))
    return {
        "@context": {"@vocab": "https://schema.org", "fm": "https://familymiro.local"},
        "@id": f"urn:fm:taskgrid:{getattr(doc, 'id', 0)}",
        "@type": "fm:TaskGrid",
        "license": "MIT",
        "document_title": getattr(doc, "title", "Project-Spec"),
        "generated_at": start.isoformat(),
        "total_tasks": len(tasks),
        "tasks": tasks,
    }

def render_task_grid_docx_bytes(doc, template_path: str | None = None) -> bytes:
    grid = build_json_task_grid(doc)
    try:
        from docxtpl import DocxTemplate
        if template_path:
            tpl = DocxTemplate(template_path)
            tpl.render(grid)
            buf = io.BytesIO()
            tpl.save(buf)
            return buf.getvalue()
    except Exception:
        pass
    import docx
    d = docx.Document()
    d.add_heading(f"\u0413\u0440\u0430\u0444\u0438\u043a \u0441\u0440\u043e\u043a\u043e\u0432 \u0438 \u043f\u0440\u0438\u043e\u0440\u0438\u0442\u0435\u0442\u043e\u0432: {grid['document_title']}", level=1)
    tbl = d.add_table(rows=1, cols=4)
    hdr = tbl.rows[0].cells
    hdr[0].text, hdr[1].text, hdr[2].text, hdr[3].text = "ID", "\u0417\u0430\u0434\u0430\u0447\u0430", "\u041f\u0440\u0438\u043e\u0440\u0438\u0442\u0435\u0442", "\u0414\u0435\u0434\u043b\u0430\u0439\u043d"
    for t in grid["tasks"]:
        row = tbl.add_row().cells
        row[0].text, row[1].text, row[2].text, row[3].text = t["task_id"], t["name"], t["priority"], t["deadline"]
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()
