from django.http import Http404, HttpResponse

SEO_ARTICLES = [
    {
        "slug": "lestnica-kzh-armatura-beton",
        "title": "Монолитная лестница КЖ: как проверить бетон, опалубку и арматуру до заливки",
        "description": "Пошаговый разбор расхода бетона В25, коэффициента армирования А500С/А240 и типичных ошибок опалубки.",
        "topic": "Расчёт монолитной лестницы КЖ (бетон, опалубка, арматура)",
        "crumb_source": "Нормативная сводка КЖ / СП 63.13330",
        "points": [
            "Проверяйте коэффициент армирования в кг/м3 до заказа металла — типовой рабочий коридор для маршей и площадок 60–190 кг/м3.",
            "Закладывайте запас +3% на товарный бетон и +5% на арматуру с учётом нахлёстов и отгибов.",
            "До приёмки миксера фиксируйте фото защитного слоя, фиксаторов и анкеровки в перекрытие.",
        ],
    },
    {
        "slug": "peremychki-pb-pr-specifikaciya",
        "title": "Маркировочный план перемычек ПБ, ПР, ПП: как не ошибиться в ведомости",
        "description": "Сверка отметок, опирания и количества сборных и монолитных перемычек по рабочим чертежам.",
        "topic": "Проверка плана и спецификации перемычек ПБ/ПР/ПП",
        "crumb_source": "Справочник узлов АР/КЖ / ГОСТ 948-2016",
        "points": [
            "Сверяйте марки отдельно по каждой отметке этажа (+3.000, +6.000, +9.000, +12.000), чтобы не задвоить типовые проёмы.",
            "Отделяйте штамп и титульные реквизиты листа от конструктивных строк спецификации.",
            "Проверяйте глубину опирания на кладку до заказа партии с завода.",
        ],
    },
    {
        "slug": "shtukaturka-po-mayakam-sp-71",
        "title": "Штукатурка стен по маякам: как посчитать чистую площадь без переплаты за проёмы",
        "description": "Вычет окон и дверей, армирование толстого слоя и выбор грунта под газоблок и бетон.",
        "topic": "Расчёт штукатурки и отделки стен с вычетом проёмов",
        "crumb_source": "База крох Ёжика / СП 71.13330",
        "points": [
            "Площадь оконных и дверных проёмов вычитается из площади стен, а откосы считаются отдельно в погонных метрах.",
            "При слое свыше 25 мм требуется армирование стеклотканевой сеткой 5х5 мм.",
            "Газоблок грунтуется составами глубокого проникновения, а бетоноконтакт применяется только по плотному бетону.",
        ],
    },
]

def seo_blog_index_view(request):
    cards = "".join(
        f"<article style='background:#fff;border:1px solid #e2e8f0;border-radius:14px;padding:18px;'>"
        f"<div style='font-size:11px;color:#0369a1;font-weight:700;'>{a['crumb_source']}</div>"
        f"<h2 style='margin:6px 0;font-size:18px;'><a href='/blog/{a['slug']}/' style='color:#0f172a;text-decoration:none;'>{a['title']}</a></h2>"
        f"<p style='margin:0 0 12px;font-size:13px;color:#475569;line-height:1.5;'>{a['description']}</p>"
        f"<div style='display:flex;gap:8px;flex-wrap:wrap;'>"
        f"<a href='/blog/{a['slug']}/' style='font-size:12px;font-weight:700;color:#0284c7;text-decoration:none;'>Читать разбор &rarr;</a>"
        f"<a href='/intake/?topic={a['slug']}' style='font-size:12px;font-weight:700;color:#059669;text-decoration:none;'>Рассчитать свой план &rarr;</a>"
        f"</div></article>"
        for a in SEO_ARTICLES
    )
    html = (
        "<!doctype html><html lang='ru'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        "<title>Блог и разборы узлов КЖ, АР и отделки</title>"
        "<meta name='description' content='Практические разборы чертежей, ведомостей материалов и смет по СП и ГОСТ.'>"
        "</head><body style='margin:0;background:#f8fafc;color:#0f172a;font-family:system-ui;padding:24px;'>"
        "<main style='max-width:920px;margin:auto;'>"
        "<div style='display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:18px;'>"
        "<h1 style='margin:0;font-size:24px;'>Блог и инженерные разборы</h1>"
        "<a href='/intake/' style='padding:9px 14px;border-radius:10px;background:#059669;color:#fff;text-decoration:none;font-size:13px;font-weight:700;'>Загрузить план на расчёт</a></div>"
        f"<div style='display:grid;gap:14px;'>{cards}</div></main></body></html>"
    )
    return HttpResponse(html)

def seo_blog_article_view(request, slug: str):
    art = next((a for a in SEO_ARTICLES if a["slug"] == slug), None)
    if not art:
        raise Http404("Статья не найдена")
    li = "".join(f"<li style='margin-bottom:8px;'>{pt}</li>" for pt in art["points"])
    ld_json = (
        '{"@context":"https://schema.org","@type":"Article",'
        f'"headline":"{art["title"]}","description":"{art["description"]}"}}'
    )
    html = (
        f"<!doctype html><html lang='ru'><head><meta charset='utf-8'>"
        f"<meta name='viewport' content='width=device-width,initial-scale=1'>"
        f"<title>{art['title']}</title>"
        f"<meta name='description' content='{art['description']}'>"
        f"<script type='application/ld+json'>{ld_json}</script></head>"
        f"<body style='margin:0;background:#f8fafc;color:#0f172a;font-family:system-ui;padding:24px;'>"
        f"<article style='max-width:780px;margin:auto;background:#fff;border:1px solid #e2e8f0;border-radius:16px;padding:24px;'>"
        f"<a href='/blog/' style='font-size:12px;color:#0369a1;text-decoration:none;'>&larr; Все разборы</a>"
        f"<h1 style='font-size:24px;margin:10px 0 8px;'>{art['title']}</h1>"
        f"<div style='font-size:12px;color:#64748b;margin-bottom:14px;'>Источник крох: {art['crumb_source']}</div>"
        f"<p style='font-size:15px;line-height:1.6;color:#334155;'>{art['description']}</p>"
        f"<ul style='font-size:14px;line-height:1.65;color:#0f172a;padding-left:20px;'>{li}</ul>"
        f"<div style='margin-top:20px;padding-top:14px;border-top:1px solid #e2e8f0;'>"
        f"<a href='/intake/?topic={art['slug']}' style='display:inline-block;padding:11px 18px;border-radius:10px;"
        f"background:#059669;color:#fff;text-decoration:none;font-size:14px;font-weight:800;'>"
        f"Проверить свой PDF / DWG по этой теме &rarr;</a></div></article></body></html>"
    )
    return HttpResponse(html)

def seo_blog_sitemap_view(request):
    base = request.build_absolute_uri("/").rstrip("/")
    urls = [f"{base}/", f"{base}/intake/", f"{base}/blog/"] + [
        f"{base}/blog/{a['slug']}/" for a in SEO_ARTICLES
    ]
    body = "".join(f"<url><loc>{u}</loc></url>" for u in urls)
    xml = f'<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://sitemaps.org">{body}</urlset>'
    return HttpResponse(xml, content_type="application/xml; charset=utf-8")
