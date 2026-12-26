import re
from pathlib import Path
from django.shortcuts import redirect, render
from storage_control.models import KeyChangeAuditLog, PurchaseRequest
from storage_control.services.active_client_sync import get_active_client
from storage_control.services.dag_montecarlo_engine import load_and_validate_yaml

STAMP_MARKERS = (
    "ооо ", "ооо\u00ab", "ао ", "ао\u00ab", "оао ", "пао ",
    "адрес:", "e-mail", "регистрационный номер", "сро-", "саморегулируем",
    "взам. инв", "инв. №", "инв. n", "подпись и дата", "кадастров",
    "рабочая документация", "заказчик:", "москва, 20",
    "строительство конструкторского", "с разработкой проектной",
)

SECTION_PRESETS = {
    "КЖ": [
        ("KZH-01-FORMWORK", "Опалубка, стойки и геометрия КЖ / лестницы", "ГЭСН 06-01-001-01", "м2", 0.65, []),
        ("KZH-02-REBAR", "Армирование каркасов (А500С / А240, нахлёсты, фиксаторы)", "ГЭСН 06-01-015-01", "т", 9.5, ["KZH-01-FORMWORK"]),
        ("KZH-03-CONCRETE", "Укладка и вибрирование бетона", "ГЭСН 06-01-005-01", "м3", 1.2, ["KZH-02-REBAR"]),
        ("KZH-04-CURE", "Уход за бетоном, распалубка и контроль прочности", "ГЭСН 06-01-010-01", "м3", 0.4, ["KZH-03-CONCRETE"]),
    ],
    "АР": [
        ("AR-01-WALLS", "Кладка стен и внутренних перегородок (АР)", "ГЭСН 08-02-001-01", "м3", 1.8, []),
        ("AR-02-OPENINGS", "Перемычки, оконные и дверные проёмы (АР)", "ГЭСН 09-04-006-01", "шт.", 0.9, ["AR-01-WALLS"]),
        ("AR-03-ENVELOPE", "Утепление, гидроизоляция и узлы примыканий (АР)", "ГЭСН 12-01-015-01", "м2", 0.55, ["AR-02-OPENINGS"]),
    ],
    "DWG": [
        ("CAD-01-LAYERS", "Сверка слоёв, осей и масштаба чертежа DWG/DXF", "СПДС / ГОСТ Р 21.101", "лист", 0.5, []),
        ("CAD-02-BLOCKS", "Проверка спецификации блоков и марок с чертежа", "Ведомость РД", "поз.", 0.25, ["CAD-01-LAYERS"]),
    ],
}

def _strip_prefix(raw: str) -> str:
    txt = re.sub(r"^\[#[^\]]+\]\s*", "", (raw or "").strip())
    return re.sub(r"^ПОЗ-\d+\s+", "", txt).strip()

def _is_stamp_line(text: str) -> bool:
    low = (text or "").lower()
    if any(m in low for m in STAMP_MARKERS):
        return True
    return bool(re.fullmatch(r"\d{2}\.\d{4}-[а-яa-z0-9\-]+", text.strip(), re.I))

def extract_object_passport(client_id: int) -> dict:
    passport = {"designer": "", "customer": "", "doc_code": "", "address": "", "cadastral": "", "sro": "", "email": ""}
    if not client_id:
        return passport
    for row in PurchaseRequest.objects.filter(material_name__startswith=f"[#{int(client_id)} ").order_by("id")[:40]:
        txt = _strip_prefix(row.material_name)
        low = txt.lower()
        if not passport["designer"] and ("ооо " in low or "ооо\u00ab" in low):
            passport["designer"] = txt[:110]
        elif not passport["customer"] and ("заказчик" in low or "ао " in low or "ао\u00ab" in low):
            passport["customer"] = re.sub(r"^заказчик:\s*", "", txt, flags=re.I)[:110]
        if not passport["doc_code"]:
            m = re.search(r"\b\d{2}\.\d{4}-[А-ЯA-Z0-9\-]+\b", txt)
            if m:
                passport["doc_code"] = m.group(0)
        if not passport["cadastral"]:
            m = re.search(r"\b\d{2}:\d{2}:\d{6,7}:\d+\b", txt)
            if m:
                passport["cadastral"] = m.group(0)
        if not passport["sro"]:
            m = re.search(r"СРО-[А-ЯA-Z0-9\-]+", txt, re.I)
            if m:
                passport["sro"] = m.group(0)
        if not passport["email"]:
            m = re.search(r"[\w.\-]+@[\w.\-]+\.\w+", txt)
            if m:
                passport["email"] = m.group(0)
        if not passport["address"] and ("адрес:" in low or "тула," in low or "ул." in low):
            passport["address"] = re.sub(r"^адрес:\s*", "", txt, flags=re.I)[:110]
    return passport

def inspect_cad_or_volume_file(abs_path: Path) -> list[str]:
    ext = abs_path.suffix.lower()
    lines = []
    if ext == ".dxf":
        try:
            import ezdxf
            doc = ezdxf.readfile(str(abs_path))
            layers = sorted({e.dxf.layer for e in doc.modelspace() if getattr(e.dxf, "layer", "")})
            if layers:
                lines.append("DWG/DXF слои: " + ", ".join(layers[:25]))
            for ent in doc.modelspace():
                if ent.dxftype() in ("TEXT", "MTEXT"):
                    txt = ent.plain_text() if hasattr(ent, "plain_text") else getattr(ent.dxf, "text", "")
                    if txt and txt.strip():
                        lines.append(txt.strip()[:140])
                if len(lines) >= 60:
                    break
        except Exception:
            pass
    elif ext == ".dwg":
        raw = abs_path.read_bytes()[:400000]
        tokens = re.findall(rb"[A-Za-z0-9_.\-]{4,40}", raw)
        uniq = list(dict.fromkeys(t.decode("ascii", errors="ignore") for t in tokens))[:25]
        lines.append(f"DWG чертёж ({abs_path.name}): извлечено токенов {len(uniq)}")
        if uniq:
            lines.append("DWG метки: " + ", ".join(uniq[:15]))
    return lines

def build_full_nodes_map(client_id: int = 0, client_name: str = "") -> dict:
    nodes: dict[str, dict] = {}
    blob = (client_name or "").lower()
    if client_id:
        idx = 0
        for row in PurchaseRequest.objects.filter(material_name__startswith=f"[#{int(client_id)} ").order_by("id")[:40]:
            clean = _strip_prefix(row.material_name)
            if not clean or _is_stamp_line(clean):
                continue
            idx += 1
            code = f"OBJ-{client_id}-{idx:02d}"
            nodes[code] = {
                "code": code,
                "title": clean[:68],
                "gesn_code": "По ведомости объекта",
                "depends_on": [f"OBJ-{client_id}-{idx - 1:02d}"] if idx > 1 else [],
                "unit": row.unit or "шт.",
                "norm_hours_per_unit": float(row.required_qty or 1.0),
                "typical_solutions": [{"problem": f"Отклонение по «{clean[:40]}»", "solution": "Сверить с листом РД / DWG"}],
            }
            blob += " " + clean.lower()
    sec_key = "КЖ" if any(k in blob for k in ("кж", "лестниц", "арматур", "бетон", "монолит")) else ("DWG" if any(k in blob for k in ("dwg", "dxf", "autocad", "черт")) else ("АР" if re.search(r"\bар\b|архитектур|кладк|перегород|фасад", blob) else ""))
    if sec_key:
        for code, title, gesn, unit, norm_h, deps in SECTION_PRESETS[sec_key]:
            nodes.setdefault(code, {"code": code, "title": title, "gesn_code": gesn, "depends_on": deps, "unit": unit, "norm_hours_per_unit": norm_h, "typical_solutions": [{"problem": f"Отклонение по узлу {sec_key}", "solution": f"Проверить по {gesn} и приложить фото"}]})
    elif not nodes:
        for n in load_and_validate_yaml().get("nodes", []):
            nodes[n["code"]] = n
    return nodes

def list_site_issues(client_id: int, client_name: str = "") -> list[dict]:
    nodes_map = build_full_nodes_map(client_id, client_name)
    rows = []
    for lg in KeyChangeAuditLog.objects.filter(scope=f"site_issue_{client_id}").order_by("-id"):
        parts = (lg.old_alias or "").split("|", 2)
        node_code = parts[0] if parts else next(iter(nodes_map), "NODE-01")
        node = nodes_map.get(node_code) or {"code": node_code, "title": node_code, "gesn_code": "По разделу РД", "depends_on": [], "unit": "поз.", "norm_hours_per_unit": 1.0, "typical_solutions": []}
        rows.append({"id": lg.id, "status": "RESOLVED" if lg.action == "SITE_ISSUE_RESOLVED" else "OPEN", "node": node, "problem": parts[1] if len(parts) > 1 else "", "solution": parts[2] if len(parts) > 2 else "", "owner": lg.new_alias or "Прораб"})
    return rows

def site_issue_resolver_view(request):
    ctx = get_active_client()
    cid = int(ctx["id"])
    nodes_map = build_full_nodes_map(cid, ctx["name"])
    nodes_list = list(nodes_map.values())
    passport = extract_object_passport(cid)
    if request.method == "POST":
        node_code = (request.POST.get("node_code") or (nodes_list[0]["code"] if nodes_list else "NODE-01")).strip()
        tips = (nodes_map.get(node_code) or {}).get("typical_solutions") or []
        problem = (request.POST.get("problem") or (tips[0]["problem"] if tips else "Отклонение по узлу")).strip()[:90]
        solution = (request.POST.get("solution") or (tips[0]["solution"] if tips else "Решение по регламенту")).strip()[:110]
        owner = (request.POST.get("owner") or "Прораб + Бригада").strip()[:50]
        KeyChangeAuditLog.objects.create(action="SITE_ISSUE_OPEN", canonical_key=f"ISSUE-{cid}-{node_code}", old_alias=f"{node_code}|{problem}|{solution}", new_alias=owner, scope=f"site_issue_{cid}")
        from storage_control.services.yozhik_eternity_keeper import yozhik_move_to_eternity
        yozhik_move_to_eternity(cid, "инцидент / изъян", f"{node_code}: {problem} -> {solution}")
        return redirect("/site-issues/")
    resolve_id = request.GET.get("resolve", "").strip()
    if resolve_id.isdigit():
        KeyChangeAuditLog.objects.filter(id=int(resolve_id), scope=f"site_issue_{cid}").update(action="SITE_ISSUE_RESOLVED")
        return redirect("/site-issues/")
    return render(request, "site_issues.html", {"client": ctx, "nodes": nodes_list, "issues": list_site_issues(cid, ctx["name"]), "passport": passport, "has_passport": any(passport.values())})
