from storage_control.services.engineering_ontology import classify_engineering_line

def parse_precise_table_rows(text: str) -> list[dict]:
    out = []
    for raw in (text or "").splitlines():
        item = classify_engineering_line(raw)
        if item:
            out.append(item)
    return out
