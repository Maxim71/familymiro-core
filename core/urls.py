from storage_control.views import outbox_status_api
from storage_control.views import b2b_orders_api, b2b_orders_csv_api
from storage_control.views import blocked_analogs_api
from storage_control.views import analogs_api
from storage_control.views import stock_allocate_api
from storage_control.views import shop_feed_api
from storage_control.views import wms_buckets_api
from storage_control.views import attach_qc_api
from storage_control.views import sku_prices_api
from storage_control.views import quote_csv_api
from storage_control.views import manager_console_view
from storage_control.views import supplier_prices_api
from storage_control.views import quote_api
from storage_control.views import docs_registry_api
from storage_control.views import behavior_rules_api
from storage_control.views import wipe_doc_api
from storage_control.views import record_fact_api
from storage_control.views import wagon_status_api
# -*- coding: utf-8 -*-
from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    path("api/outbox-status/", outbox_status_api, name="outbox_status_api"),
    path("api/b2b-orders/<int:doc_id>/", b2b_orders_api, name="b2b_orders_api"),
    path("api/b2b-orders/<int:doc_id>/csv/", b2b_orders_csv_api, name="b2b_orders_csv_api"),
    path("api/blocked-analogs/", blocked_analogs_api, name="blocked_analogs_api"),
    path("api/analogs/<int:doc_id>/", analogs_api, name="analogs_api"),
    path("api/stock-allocate/", stock_allocate_api, name="stock_allocate_api"),
    path("api/shop-feed/", shop_feed_api, name="shop_feed_api"),
    path("api/wms-buckets/<int:doc_id>/", wms_buckets_api, name="wms_buckets_api"),
    path("api/attach-qc/", attach_qc_api, name="attach_qc_api"),
    path("api/sku-prices/", sku_prices_api, name="sku_prices_api"),
    path("api/quote/<int:doc_id>/csv/", quote_csv_api, name="quote_csv_api"),
    path("manager-console/", manager_console_view, name="manager_console_view"),
    path("api/supplier-prices/", supplier_prices_api, name="supplier_prices_api"),
    path("api/quote/<int:doc_id>/", quote_api, name="quote_api"),
    path("api/docs-registry/<int:doc_id>/", docs_registry_api, name="docs_registry_api"),
    path("api/behavior-rules/", behavior_rules_api, name="behavior_rules_api"),
    path("api/wipe-doc/", wipe_doc_api, name="wipe_doc_api"),
    path("api/record-fact/", record_fact_api, name="record_fact_api"),
    path("api/wagon-status/<int:doc_id>/", wagon_status_api, name="wagon_status_api_root"),
    # Главный пульт админки и ИИ-обучения Нежика
    path('admin/', admin.site.urls),
    
    # 🚀 ПОЛНАЯ СЦЕПКА: Подключаем все 23 интерфейса Бронепоезда на корень сайта!
    path('', include('storage_control.urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
