from decimal import Decimal
from django.utils import timezone
from storage_control.models import MaterialPriceCatalog, PurchaseRequest

SEED_PRICES = [
    ("реле", "Реле промежуточное 230В AC 4 гр. конт.", Decimal("680"), "IEK РЭК77/4 230В / Finder 55.34", Decimal("540"), "ЭТМ Тула / Русский Свет"),
    ("optidin", "Выключатель автоматический OptiDin ВМ63", Decimal("490"), "IEK ВА47-29 / EKF PROxima 6кА", Decimal("395"), "ЭТМ Тула / КЭАЗ"),
    ("датчик", "Датчик уровня / давления ИТП", Decimal("3400"), "ОВЕН ПД100 / ДС.ПВТ", Decimal("2890"), "ОВЕН / ТулаАвтоматика"),
    ("клоп", "Клапан противопожарный КЛОП-2(60)-НО", Decimal("14800"), "Веза КПУ-1Н / Сигма-Вент", Decimal("13100"), "Веза-Москва / ГалВент"),
    ("арматур", "Арматура строительная А500С (ГОСТ 34028)", Decimal("64000"), "А500С НЛМК-Калуга", Decimal("61500"), "НЛМК / Металлсервис Тула"),
    ("кабел", "Кабель силовой / слаботочный нг(А)-LS / FRLS", Decimal("95"), "Кабель ГОСТ Рэксант / Электрокабель", Decimal("81"), "ЭТМ Тула / Русский Свет"),
]

def sync_all_tomes_prices(query: str = "", doc_id=None) -> dict:
    for kw, cname, bp, aname, ap, sup in SEED_PRICES:
        MaterialPriceCatalog.objects.get_or_create(keyword=kw, defaults={"canonical_name": cname, "base_price": bp, "analog_name": aname, "analog_price": ap, "supplier": sup})
    catalog = list(MaterialPriceCatalog.objects.all())
    DocModel = PurchaseRequest._meta.get_field("document").related_model
    all_docs = list(DocModel.objects.all().order_by("-id")[:30])
    reqs_qs = PurchaseRequest.objects.select_related("document").all()
    if doc_id and str(doc_id).isdigit():
        reqs_qs = reqs_qs.filter(document_id=int(doc_id))
    elif all_docs:
        reqs_qs = reqs_qs.filter(document_id=all_docs[0].id)
    reqs = list(reqs_qs.order_by("id")[:25])
    cards, tot_base, tot_partner = [], 0.0, 0.0
    for r in reqs:
        nm = (r.material_name or "").strip()
        low = nm.lower()
        qty = max(float(r.required_qty or 1.0), 0.1)
        hit = next((c for c in catalog if c.keyword in low), None)
        bp = float(hit.base_price) if hit else (6800.0 if "бетон" in low else 1250.0)
        ap = float(hit.analog_price) if hit else round(bp * 0.86, 0)
        aname = hit.analog_name if hit else f"Партнёрский аналог (-14%)"
        sup = hit.supplier if hit else "Партнёрская лига (Тула / МО)"
        img = getattr(hit, "image_url", "") if hit else ""
        s_b, s_p = round(bp * qty, 0), round(ap * qty, 0)
        tot_base += s_b
        tot_partner += s_p
        cards.append({"name": nm, "qty": r.required_qty, "unit": r.unit, "base_price": int(bp), "analog_name": aname, "analog_price": int(ap), "saving": int(max(0, s_b - s_p)), "supplier": sup, "image_url": img, "tome": r.document.title if r.document else ""})
    return {"cards": cards, "all_docs": all_docs, "tot_base": int(tot_base), "tot_partner": int(tot_partner), "tot_saving": int(max(0, tot_base - tot_partner)), "radar_rows": []}
