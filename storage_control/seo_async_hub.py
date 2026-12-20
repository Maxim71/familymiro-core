import asyncio, json
from django.http import HttpResponse
from storage_control.services.active_client_sync import get_active_client
from storage_control.services.finishing_estimator_yozhik import build_house_finishing_kp

async def _gather_seo_layers(area_m2: float, title: str):
    def _kp():
        return build_house_finishing_kp(area_m2=area_m2, client_name=title, save_to_db=False)
    def _existing_seo():
        extra = {}
        try:
            from storage_control.services import seo_market_generator
            extra["market_gen"] = dir(seo_market_generator)[:6]
        except Exception:
            pass
        try:
            from storage_control.services import jsonld_finishing_processor
            extra["jsonld_proc"] = dir(jsonld_finishing_processor)[:6]
        except Exception:
            pass
        return extra
    return await asyncio.gather(asyncio.to_thread(_kp), asyncio.to_thread(_existing_seo))

def seo_ssr_hub_view(request):
    ctx = get_active_client()
    kp, layers = asyncio.run(_gather_seo_layers(ctx["area_m2"], ctx["name"]))
    schema = {
        "@context": "https://schema.org",
        "@type": "Service",
        "name": f"??????? ? ?????????? ?????? ??? ???? ? {ctx['name']}",
        "areaServed": "?????? ? ?????????? ???????",
        "offers": {"@type": "Offer", "priceCurrency": "RUB", "price": round(kp["total_rub"])},
    }
    cards = "".join(f"<article style='background:#fff;border:1px solid #e2e8f0;border-radius:12px;padding:14px;'><h3>{r['zone']} ? {r['work']}</h3><p>{r['material']} ({r['qty']} {r['unit']})</p><strong>{r['sum_rub']:,.0f} &#8381;</strong></article>" for r in kp["rows"])
    return HttpResponse(f"""<!doctype html><html lang='ru'><head><meta charset='utf-8'><title>??????? ? ?????? ??? ???? ? ?????????? ????? ? ???????? 24 ???.</title><meta name='description' content='?????? ?????? ??????? ? ??????? ?? ?????? ????/???, ????????? ?????? ? ??????????? ?????? 10%.'><script type='application/ld+json'>{json.dumps(schema, ensure_ascii=False)}</script></head><body style='background:#f8fafc;color:#0f172a;font-family:system-ui;padding:24px;max-width:980px;margin:auto;'><header><h1>??????? ? ?????? ??? ???? ? ????? ?????? ?? ?????????</h1><p>??????? ?????? ({ctx['area_m2']:.0f} ?&sup2;): <b>{kp['total_rub']:,.0f} &#8381;</b> &middot; ????????? SEO-??????: <code>{layers}</code></p></header><main style='display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:12px;margin-top:16px;'>{cards}</main></body></html>""")

def sitemap_xml_view(request):
    host = request.get_host()
    urls = ["/", "/client/", "/seo-feed/"]
    xml = "<?xml version='1.0' encoding='UTF-8'?><urlset xmlns='http://sitemaps.org'>" + "".join(f"<url><loc>http://{host}{u}</loc></url>" for u in urls) + "</urlset>"
    return HttpResponse(xml, content_type="application/xml")
