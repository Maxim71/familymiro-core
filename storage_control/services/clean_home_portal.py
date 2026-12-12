from django.http import HttpResponse
from storage_control.models import PurchaseRequest
from storage_control.services.pipeline_gatekeeper import evaluate_wagon_gates

def _valid_row(s):
    t = (s or "").strip()
    return len(t) >= 10 and not t[0].islower() and "K1 K1" not in t

def render_clean_home(request):
    DocM = PurchaseRequest._meta.get_field("document").related_model
    doc = DocM.objects.order_by("-id").first()
    did = getattr(doc, "id", 80)
    title = getattr(doc, "title", "\u041d\u043e\u0432\u044b\u0439 \u043e\u0431\u044a\u0435\u043a\u0442")
    g = evaluate_wagon_gates(doc)
    items = [r for r in PurchaseRequest.objects.filter(document=doc).order_by("id") if _valid_row(r.material_name)][:4] if doc else []
    rows = "".join(f"<div style='padding:10px 14px;border-bottom:1px solid #1e293b;display:flex;justify-content:space-between;'><span>{r.material_name}</span><b style='color:#34d399;'>{r.required_qty} {r.unit}</b></div>" for r in items)
    cells = [
        ("fm:node[1,1]", "1. \u041f\u0440\u043e\u0435\u043a\u0442 \u0438 \u043e\u043d\u0442\u043e\u043b\u043e\u0433\u0438\u044f", "\u0420\u0430\u0437\u0431\u043e\u0440 PDF / Excel / DWG", f"/wagon/1/?doc_id={did}", "#38bdf8"),
        ("fm:node[1,2]", f"2. \u0421\u043a\u043b\u0430\u0434 ({g['accepted_count']}/{g['total_count']})", "\u041f\u0440\u0438\u0451\u043c\u043a\u0430, \u0422\u0422\u041d \u0438 \u0425\u043e\u043b\u043e\u0434\u043d\u044b\u0439 \u0432\u0437\u043e\u0440", f"/wagon/2/?doc_id={did}", "#0ea5e9"),
        ("fm:node[2,1]", "3. \u0423\u0447\u0430\u0441\u0442\u043e\u043a \u043f\u0440\u043e\u0440\u0430\u0431\u0430", "\u041f\u0438\u0440\u043e\u0433\u0438 \u0441\u0442\u0435\u043d 1-5 \u0438 \u0440\u0430\u0441\u0445\u043e\u0434 \u043d\u0430 \u043c2", f"/wagon/3/?doc_id={did}&area=120", "#10b981"),
        ("fm:node[2,2]", "4. \u0410\u043a\u0442\u044b \u0410\u041e\u0421\u0420 344/\u043f\u0440", "\u0426\u0435\u043f\u043e\u0447\u043a\u0430 \u0444\u0430\u043a\u0442\u043e\u0432 \u0438 \u0440\u0435\u0435\u0441\u0442\u0440 Excel", f"/wagon/9/aosr/?doc_id={did}", "#a855f7"),
    ]
    grid = "".join(f"<a href='{u}' style='background:#0f172a;border:1px solid {c};border-radius:14px;padding:18px;text-decoration:none;color:#fff;'><div style='font-size:11px;color:{c};font-family:monospace;'>{code_id}</div><div style='font-size:18px;font-weight:800;margin:6px 0;'>{nm}</div><div style='font-size:13px;color:#94a3b8;'>{ds}</div></a>" for code_id, nm, ds, u, c in cells)
    html = f"""<!doctype html><html><head><meta charset='utf-8'><title>FamilyMiro [fm:] Assistant Matrix</title></head>
    <body style='background:#060b16;color:#e2e8f0;font-family:system-ui;padding:28px 20px;max-width:1040px;margin:auto;'>
      <div style='display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;margin-bottom:18px;'>
        <div><h1 style='margin:0;font-size:24px;color:#fff;'>FamilyMiro [fm:] &middot; \u041c\u0430\u0442\u0440\u0438\u0446\u0430 \u0410\u0441\u0441\u0438\u0441\u0442\u0435\u043d\u0442\u0430</h1><div style='color:#94a3b8;font-size:13px;'>\u041e\u0431\u044a\u0435\u043a\u0442: <b style='color:#38bdf8;'>{title}</b></div></div>
        <div style='display:flex;gap:8px;flex-wrap:wrap;'>
          <a href='/nodes/?doc_id={did}' style='padding:7px 12px;border-radius:8px;border:1px solid #38bdf8;color:#38bdf8;text-decoration:none;font-size:13px;'>\u0423\u0437\u043b\u044b \u0438 \u0441\u0435\u0447\u0435\u043d\u0438\u044f</a>
          <a href='/docs/fm/cube/' style='padding:7px 12px;border-radius:8px;border:1px solid #a855f7;color:#c084fc;text-decoration:none;font-size:13px;'>\u041a\u0443\u0431 [fm:]</a>
          <a href='/tasks/grid/?doc_id={did}' style='padding:7px 12px;border-radius:8px;border:1px solid #10b981;color:#34d399;text-decoration:none;font-size:13px;'>\u0421\u0440\u043e\u043a\u0438 \u0438 Word</a>
          <a href='/modules/' style='padding:7px 12px;border-radius:8px;border:1px solid #334155;color:#cbd5e1;text-decoration:none;font-size:13px;'>\u041c\u043e\u0434\u0443\u043b\u0438</a>
          <a href='/classic/' style='padding:7px 12px;border-radius:8px;border:1px solid #334155;color:#94a3b8;text-decoration:none;font-size:13px;'>\u0412\u0435\u0434\u043e\u043c\u043e\u0441\u0442\u044c \u0437\u0430\u043a\u0443\u043f\u043e\u043a</a>
        </div>
      </div>
      <div style='background:#0b1628;border:1px solid #0ea5e9;border-radius:12px;padding:14px 18px;margin-bottom:18px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;'>
        <div><b style='color:#38bdf8;'>\u0410\u0441\u0441\u0438\u0441\u0442\u0435\u043d\u0442 [fm:]:</b> <span>{g['blocker_title']}</span></div>
        <a href='{g['next_url']}' style='padding:9px 16px;border-radius:8px;background:#0ea5e9;color:#020617;font-weight:700;text-decoration:none;'>{g['next_label']}</a>
      </div>
      <div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(320px,1fr));gap:14px;margin-bottom:18px;'>{grid}</div>
      <div style='background:#0f172a;border:1px solid #1e293b;border-radius:12px;overflow:hidden;'>{rows}</div>
    </body></html>"""
    return HttpResponse(html)
