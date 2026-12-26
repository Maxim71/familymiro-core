import re
from storage_control.models import PurchaseRequest

NOISE_PREFIXES = ("ral ", "см.", "примечан", "двери оборудовать", "строительство ", "документац")

def clean_parsed_spec_name(raw_name: str) -> tuple[str, float | None]:
    txt = re.sub(r"\s+", " ", (raw_name or "")).strip()
    low = txt.lower()
    if any(low.startswith(p) for p in NOISE_PREFIXES) or len(txt) < 5:
        return "", None
    # Strip trailing table matrix digits like "2100 1050 1 0 1 0 0 0 0 0"
    m_tail = re.search(r"(?:\s+\d{1,4}){4,}$", txt)
    recovered_qty = None
    if m_tail:
        nums = [int(x) for x in m_tail.group(0).split() if 0 < int(x) < 100]
        if nums:
            recovered_qty = float(sum(nums))
        txt = txt[:m_tail.start()].strip()
    return txt, recovered_qty

def sanitize_database_spec_items() -> dict:
    removed, fixed = 0, 0
    for item in PurchaseRequest.objects.all():
        clean_name, rec_qty = clean_parsed_spec_name(item.material_name)
        if not clean_name:
            item.delete()
            removed += 1
            continue
        changed = False
        if clean_name != item.material_name:
            item.material_name = clean_name[:180]
            changed = True
        if rec_qty and (not item.required_qty or float(item.required_qty) <= 0.05):
            item.required_qty = rec_qty
            changed = True
        if changed:
            item.save()
            fixed += 1
    return {"removed_noise_notes": removed, "cleaned_spec_rows": fixed}

def build_duty_mark_sheet() -> list[dict]:
    import json
    import os
    from django.conf import settings

    prices_map = {}
    cache_path = os.path.join(settings.BASE_DIR, "price_relay_cache.json")
    if os.path.exists(cache_path):
        try:
            with open(cache_path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
                if isinstance(data, dict):
                    prices_map = data.get("prices", {}) or {}
        except Exception:
            prices_map = {}

    cards = []
    qs = PurchaseRequest.objects.select_related("document").order_by("id")
    for it in qs:
        raw_name = it.material_name or ""
        clean_name, rec_qty = clean_parsed_spec_name(raw_name)
        name = clean_name or raw_name.strip() or f"Позиция #{it.id}"

        qty = float(it.required_qty or 0)
        if qty <= 0.05 and rec_qty:
            qty = float(rec_qty)
        if qty <= 0:
            qty = 1.0

        mark_parts = [p.strip() for p in (it.discipline, it.node_cabinet) if p and p.strip()]
        if mark_parts:
            mark = " / ".join(mark_parts)
        elif getattr(it, "document", None) and getattr(it.document, "title", ""):
            mark = str(it.document.title)[:32]
        else:
            mark = f"РД-{it.id:04d}"

        cached = prices_map.get(str(it.id))
        unit_price = 0.0
        partner = "Партнёрская Лига (РФ)"
        if isinstance(cached, dict):
            unit_price = float(cached.get("price") or cached.get("unit_price") or 0)
            partner = cached.get("partner") or cached.get("supplier") or partner
        elif isinstance(cached, (int, float)):
            unit_price = float(cached)

        if it.supplier_url:
            partner = it.supplier_url.replace("https://", "").replace("http://", "").split("/")[0]

        total_rub = round(qty * unit_price, 2) if unit_price > 0 else 0.0

        cards.append({
            "id": it.id,
            "mark": mark,
            "name": name,
            "qty": round(qty, 2) if qty % 1 else int(qty),
            "unit": (it.unit or "шт").strip(),
            "total_rub": total_rub,
            "supply_partner": partner,
        })
    return cards
