import re
from storage_control.models import MaterialPriceCatalog, PurchaseRequest
from storage_control.ops_models import ObjectStageEvent
from storage_control.partner_seo_bridge import PARTNER_LEAGUE

def _tokenize(text: str) -> set[str]:
    words = re.findall(r"[а-яa-z0-9]{3,}", (text or "").lower())
    stop = {"для", "под", "при", "или", "без", "поз", "объект"}
    return {w for w in words if w not in stop}

def parse_best_price(material_name: str) -> dict:
    tokens = _tokenize(material_name)
    best = None
    best_hits = 0

    for row in MaterialPriceCatalog.objects.all()[:120]:
        label = " ".join(
            str(getattr(row, field, "") or "")
            for field in ("name", "material_name", "title", "category")
        )
        hits = len(tokens & _tokenize(label))
        price_val = None
        for pf in ("price", "price_rub", "unit_price", "cost"):
            raw = getattr(row, pf, None)
            if raw not in (None, ""):
                try:
                    price_val = float(raw)
                    break
                except (TypeError, ValueError):
                    pass
        if hits > best_hits and price_val and price_val > 0:
            best_hits = hits
            best = {
                "supplier": "Каталог базы",
                "matched_name": label.strip()[:56] or material_name[:56],
                "unit_price": round(price_val, 2),
                "cashback_pct": 0,
                "source": "MaterialPriceCatalog",
            }

    for item in PARTNER_LEAGUE:
        hits = len(tokens & _tokenize(item.get("name", "")))
        if hits > best_hits:
            best_hits = hits
            best = {
                "supplier": item.get("partner", "Партнёр Лиги"),
                "matched_name": item.get("name", "")[:56],
                "unit_price": float(item.get("price") or 0),
                "cashback_pct": int(item.get("cashback_pct") or 0),
                "source": "PARTNER_LEAGUE",
            }

    if best:
        return best
    return {
        "supplier": "Снабженец: запрос счёта",
        "matched_name": "Точного совпадения нет",
        "unit_price": 0.0,
        "cashback_pct": 0,
        "source": "NEED_QUOTE",
    }

def build_prorab_buy_plan(client_id: int) -> dict:
    cid = int(client_id)
    sent_notes = set(
        ObjectStageEvent.objects.filter(
            client_id=cid,
            stage_action="PRORAB_ORDER_SENT",
        ).values_list("note", flat=True)
    )
    rows = list(
        PurchaseRequest.objects.filter(material_name__startswith=f"[#{cid} ")
        .order_by("id")[:25]
    )
    items = []
    supplier_counts: dict[str, int] = {}
    total_rub = 0.0

    for r in rows:
        clean = re.sub(r"^\[#[^\]]+\]\s*", "", (r.material_name or "").strip())
        qty = float(r.required_qty or 1.0)
        parsed = parse_best_price(clean)
        line_sum = round(qty * parsed["unit_price"], 2) if parsed["unit_price"] > 0 else 0.0
        total_rub += line_sum
        ordered = any(clean[:32] in (sn or "") for sn in sent_notes)
        supplier = parsed["supplier"]
        supplier_counts[supplier] = supplier_counts.get(supplier, 0) + 1
        items.append({
            "id": r.id,
            "name": clean[:68],
            "qty": qty,
            "unit": r.unit or "шт.",
            "supplier": supplier,
            "unit_price": parsed["unit_price"],
            "line_sum": round(line_sum),
            "cashback_pct": parsed["cashback_pct"],
            "source": parsed["source"],
            "prorab_signal": "ЖДЁМ ПОСТАВКУ" if ordered else "СРОЧНО В ЗАКАЗ",
            "ordered": ordered,
        })

    for it in items:
        cnt = supplier_counts.get(it["supplier"], 1)
        if it["source"] == "NEED_QUOTE":
            it["buyer_behavior"] = "Сбор 2–3 счетов вручную"
        elif cnt >= 2:
            it["buyer_behavior"] = f"Консолидация ({cnt} поз. в 1 рейс)"
        else:
            it["buyer_behavior"] = "Прямая закупка со склада"

    return {
        "items": items,
        "total_estimated_rub": round(total_rub),
        "pending_count": sum(1 for x in items if not x["ordered"]),
    }
