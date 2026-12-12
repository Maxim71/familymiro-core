import os, glob

ORBIT_RULES = [
    ("fm:p.1", "\u0412\u044b\u0441\u0448\u0438\u0439 \u041a\u043e\u043d\u0442\u0443\u0440: \u0401\u0436\u0438\u043a \u0438 \u041f\u0443\u043b\u044c\u0441\u0430\u0440 1.6", ("anarchic", "architect", "father", "freedom", "yozhik", "assistant")),
    ("fm:p.2", "\u041a\u043e\u043d\u0432\u0435\u0439\u0435\u0440 \u0421\u0442\u0440\u043e\u0439\u043a\u0438: \u0411\u0440\u043e\u043d\u0435\u043f\u043e\u0435\u0437\u0434 \u0438 \u041f\u0440\u043e\u0440\u0430\u0431", ("bronetrain", "capsule", "construction", "dashboard", "foreman", "journal", "photo")),
    ("fm:p.3", "\u0427\u0435\u0440\u0442\u0435\u0436\u0438, \u0423\u0437\u043b\u044b \u0438 \u041f\u0430\u0440\u0441\u0438\u043d\u0433 (\u0421\u043e\u043a\u043e\u043b/\u0427\u0435\u0440\u0435\u043f\u0430\u0445\u0430)", ("dxf", "input", "aosi", "aosr", "node", "sokol", "cold_gaze", "ontology")),
    ("fm:p.4", "\u041a\u043e\u043c\u043c\u0435\u0440\u0446\u0438\u044f, 1\u0421, \u0411\u0438\u0442\u0440\u0438\u043a\u044124 \u0438 \u0428\u043b\u044e\u0437\u044b", ("executive", "director", "global", "commercial", "integration", "tenant", "task_grid")),
]

def build_fm_projection_set() -> dict:
    tpl_files = sorted(os.path.basename(p) for p in glob.glob("storage_control/templates/storage_control/*.html"))
    svc_files = sorted(os.path.basename(p) for p in glob.glob("storage_control/services/*.py") if not p.endswith("__init__.py"))
    orbits = []
    for oid, title, kws in ORBIT_RULES:
        matched_tpl = [t for t in tpl_files if any(k in t.lower() for k in kws)]
        matched_svc = [s for s in svc_files if any(k in s.lower() for k in kws)]
        orbits.append({
            "@id": f"urn:{oid}",
            "orbit": oid,
            "title": title,
            "templates": matched_tpl,
            "services": matched_svc,
            "cardinality": len(matched_tpl) + len(matched_svc),
        })
    return {
        "@context": {"@vocab": "https://schema.org", "fm": "https://familymiro.local"},
        "@id": "urn:fm:projection-set:p",
        "@type": "fm:SetUnion",
        "formula": "fm: [p] = M(templates) U M(services) U M(anarchic_yozhik)",
        "total_templates": len(tpl_files),
        "total_services": len(svc_files),
        "orbits": orbits,
    }
