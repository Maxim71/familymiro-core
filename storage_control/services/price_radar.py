from decimal import Decimal
from django.utils import timezone
from storage_control.models import MaterialPriceCatalog, PurchaseRequest

SEED_PRICES = [
    ("реле", "Реле промежуточное 230В AC 4 гр. конт.", Decimal("680"), "IEK РЭК77/4 230В AC / Finder 55.34", Decimal("540"), "ЭТМ Тула / Русский Свет"),
    ("optidin", "Выключатель автоматический OptiDin ВМ63 (КЭАЗ)", Decimal("490"), "IEK ВА47-29 / EKF PROxima 6кА", Decimal("395"), "ЭТМ Тула / КЭАЗ"),
    ("датчик", "Датчик уровня / давления ИТП", Decimal("3400"), "ОВЕН ПД100 / ДС.ПВТ", Decimal("2890"), "ОВЕН / ТулаАвтоматика"),
    ("клоп", "Клапан противопожарный КЛОП-2(60)-НО MB(24)", Decimal("14800"), "Веза КПУ-1Н / Сигма-Вент", Decimal("13100"), "Веза-Москва / ГалВент"),
    ("арматур", "Арматура строительная А500С (ГОСТ 34028)", Decimal("64000"), "А500С НЛМК-Калуга (прямой рейс)", Decimal("61500"), "НЛМК / Металлсервис Тула"),
]

def sync_all_tomes_prices(query: str = "") -> dict:
    for kw, cname, bp, aname, ap, sup in SEED_PRICES:
        MaterialPriceCatalog.objects.get_or_create(keyword=kw, defaults={"canonical_name": cname, "base_price": bp, "analog_name": aname, "analog_price": ap, "supplier": sup})
    catalog = list(MaterialPriceCatalog.objects.all())
    all_reqs = list(PurchaseRequest.objects.select_related("document").all()[:500])
    matched_rows, q_low = [], (query or "").lower()
    active_match = None
    now = timezone.now()
    for cat in catalog:
        if cat.keyword in q_low:
            active_match = cat
        tomes = sorted({r.document.title for r in all_reqs if r.document and cat.keyword in (r.material_name or "").lower()})
        total_qty = sum(float(r.required_qty or 0) for r in all_reqs if cat.keyword in (r.material_name or "").lower())
        if tomes or cat.keyword in q_low or not q_low:
            age_days = (now - cat.updated_at).days if cat.updated_at else 0
            freshness = "Актуально" if age_days <= 14 else "Требует сверки"
            saving = round((float(cat.base_price) - float(cat.analog_price)) * max(total_qty, 1.0), 0)
            matched_rows.append({"cat": cat, "tomes_cnt": len(tomes), "total_qty": round(total_qty, 2), "saving": int(saving), "freshness": freshness})
    return {"active_match": active_match, "radar_rows": matched_rows, "catalog_count": len(catalog)}
