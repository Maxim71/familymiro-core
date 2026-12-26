import json
from django.http import HttpResponse
from storage_control.models import KeyChangeAuditLog
from storage_control.services.active_client_sync import get_active_client

PARTNER_LEAGUE = [
    {"sku": "SPC-PRO-42", "name": "Кварцвинил SPC 42 кл. + подложка", "partner": "Лига-Пол (Опт-склад)", "price": 2150, "unit": "м2", "cashback_pct": 8, "in_stock": "В наличии (Москва)"},
    {"sku": "TILE-120-S1", "name": "Керамогранит 1200x600 + клей C2TE S1", "partner": "Керамо-Партнёр Лиги", "price": 3490, "unit": "м2", "cashback_pct": 10, "in_stock": "Отгрузка 24ч"},
    {"sku": "PLASTER-MP75", "name": "Штукатурка гипсовая + сетка 5x5 + маяки", "partner": "СтройСнаб Лига", "price": 680, "unit": "м2", "cashback_pct": 7, "in_stock": "В наличии на базе"},
    {"sku": "SILL-DANKE", "name": "Подоконники Danke/Moeller + откосы", "partner": "Окна-Профи Лига", "price": 4200, "unit": "шт", "cashback_pct": 9, "in_stock": "Нарезка в размер"},
]

def partner_seo_hub_view(request):
    ctx = get_active_client()
    cid = ctx["id"]
    cname = ctx["name"]
    q = request.GET.get("q", "").strip().lower()
    picked = request.GET.get("pick", "").strip()
    notice = ""
    if picked:
        item = next((x for x in PARTNER_LEAGUE if x["sku"] == picked), None)
        if item:
            KeyChangeAuditLog.objects.create(
                action="PARTNER_LEAGUE_PICKED",
                canonical_key=f"CLIENT-{cid}",
                old_alias=item["sku"],
                new_alias=f"{item['name']} | {item['partner']} ({item['price']} руб/{item['unit']})",
                scope="partner_seo_bridge",
            )
            notice = f"&#9989; Позиция <b>{item['name']}</b> от <b>{item['partner']}</b> закреплена за объектом <b>{cname}</b>!"

    items = [x for x in PARTNER_LEAGUE if not q or q in x["name"].lower() or q in x["partner"].lower()]
    schema = {
        "@context": "https://schema.org",
        "@type": "ItemList",
        "name": "Каталог материалов Партнёрской Лиги и SEO-поиск сметы",
        "itemListElement": [{"@type": "Offer", "name": x["name"], "price": x["price"], "priceCurrency": "RUB", "seller": {"@type": "Organization", "name": x["partner"]}} for x in items],
    }
    cards = "".join(
        f"<div style='background:#fff;border:1px solid #e2e8f0;border-radius:14px;padding:16px;'>"
        f"<span style='background:#e0f2fe;color:#0284c7;padding:3px 9px;border-radius:999px;font-size:11px;font-weight:700;'>{x['partner']} &middot; {x['in_stock']}</span>"
        f"<h3 style='margin:8px 0 4px;font-size:16px;'>{x['name']}</h3>"
        f"<div style='font-size:18px;font-weight:900;color:#059669;'>{x['price']:,} &#8381; / {x['unit']} <small style='font-size:11px;color:#64748b;'>(бонус лиги {x['cashback_pct']}%)</small></div>"
        f"<div style='margin-top:10px;'><a href='?pick={x['sku']}&q={q}' style='display:inline-block;padding:7px 14px;border-radius:8px;background:#0284c7;color:#fff;text-decoration:none;font-size:12px;font-weight:700;'>&#128279; В смету клиента и Склад М-15</a></div></div>"
        for x in items
    )
    banner = f"<div style='background:#ecfdf5;border:1px solid #10b981;color:#065f46;padding:10px 14px;border-radius:10px;margin-bottom:14px;font-weight:700;'>{notice}</div>" if notice else ""
    html = (
        f"<!doctype html><html lang='ru'><head><meta charset='utf-8'>"
        f"<title>Поиск материалов SEO и Партнёрская Лига · {cname}</title>"
        f"<script type='application/ld+json'>{json.dumps(schema, ensure_ascii=False)}</script></head>"
        f"<body style='background:#f8fafc;color:#0f172a;font-family:system-ui;padding:24px;max-width:1020px;margin:auto;'>"
        f"<div style='display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #cbd5e1;padding-bottom:12px;margin-bottom:16px;flex-wrap:wrap;gap:10px;'>"
        f"<div><span style='background:#dcfce7;color:#15803d;padding:4px 10px;border-radius:999px;font-size:11px;font-weight:800;'>SEO КАТАЛОГ + ПАРТНЁРСКАЯ ЛИГА</span><h1 style='margin:6px 0 0;font-size:22px;'>Поиск материалов для объекта: {cname}</h1></div>"
        f"<div style='display:flex;gap:8px;'><a href='/client/' style='padding:8px 14px;border-radius:8px;background:#0f172a;color:#fff;text-decoration:none;font-size:12px;font-weight:700;'>В кабинет клиента &rarr;</a><a href='/warehouse/m15/' style='padding:8px 14px;border-radius:8px;border:1px solid #0284c7;color:#0284c7;text-decoration:none;font-size:12px;font-weight:700;'>Склад М-15 &rarr;</a></div></div>"
        f"{banner}"
        f"<form method='get' style='display:flex;gap:8px;margin-bottom:16px;'><input type='text' name='q' value='{q}' placeholder='SEO-поиск материала или дилера (SPC, керамогранит, штукатурка, Danke)...' style='flex:1;padding:10px 14px;border-radius:10px;border:1px solid #cbd5e1;font-size:14px;'><button type='submit' style='padding:10px 18px;border-radius:10px;border:none;background:#0284c7;color:#fff;font-weight:700;cursor:pointer;'>&#128269; Найти</button></form>"
        f"<div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(280px,1fr));gap:14px;'>{cards}</div></body></html>"
    )
    return HttpResponse(html)
