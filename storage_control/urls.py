from storage_control.views import partner_go_redirect
from storage_control.views import portal_domain_home
app_name = 'storage_control'
from storage_control.views import *
from storage_control.views import AdvancedConstructionControlView
from django.urls import path
from storage_control import views
from storage_control.client_cabinet import client_cabinet_view
from storage_control.seo_async_hub import seo_ssr_hub_view, sitemap_xml_view
from storage_control.partner_seo_bridge import partner_seo_hub_view
from storage_control.business_core import business_hub_view, dag_montecarlo_pulse_view
from storage_control.warehouse_m15 import warehouse_m15_view
from storage_control.full_path_engine import bronepoezd_full_path_view

urlpatterns = [
    path("partner-go/", partner_go_redirect, name="partner_go_redirect"),
    path("", portal_domain_home, name="portal_domain_home"),
    path("", views.clean_home_entry),
    path("train/", views.bronetrain_view),
    path("hub/", views.unified_control_hub),
    path("wagon/1/", views.wagon1_view),
    path("wagon/2/", views.wagon2),
    path("wagon/3/", views.wagon3_foreman_pies),
    path("wagon/9/", views.wagon9_aosr_pto),
    path("journals/", views.construction_journals_view),
    path("nodes/", views.construction_nodes_view),
    path("prorab/", views.prorab_cabinet_view),
    path("assistant/", views.builder_assistant_ui),
    path("executive-summary/", views.executive_summary_view),
    path("ks2-ks3/", views.ks2_ks3_view),
    path("site-compass/", views.site_compass_view),
    path("foreman-lab/", views.foreman_lab_view),
    path("warehouse/", views.warehouse_cold_gaze_etazon),
    path("warehouse/m15/", warehouse_m15_view),
    path("manager/analytics/", views.manager_brigade_analytics_api),
    path("client/", client_cabinet_view),
    path("client/<int:profile_id>/", client_cabinet_view),
    path("seo-feed/", seo_ssr_hub_view),
    path("sitemap.xml", sitemap_xml_view),
    path("partner-seo/", partner_seo_hub_view),
    path("business/", business_hub_view),
    path("engine/dag-pulse/", dag_montecarlo_pulse_view),
    path("full-path/", bronepoezd_full_path_view),
    path("proxy-logs/", views.bronepoezd_proxy_logs_view),
]

from storage_control.maneuver_gatekeeper import ninja_api, maneuver_cockpit_view

urlpatterns += [
    path("wagon/9/aosr/", views.wagon9_aosr_pto),
    path("maneuver/", maneuver_cockpit_view),
    path("api/ninja/", ninja_api.urls),
]

urlpatterns += [
    path("docs/fm/cube/", views.api_fm_cube),
]

urlpatterns += [
    path("api/wagon1/jsonld/", views.wagon1_jsonld_api),
    path("api/wagon1/click/", views.wagon1_click_api),
    path("api/wagon1/upload-sse/", views.wagon1_upload_sse_api),
    path("api/wagon1/avatar/", views.wagon1_avatar_api),
    path("api/wagon1/assistant/", views.wagon1_assistant_api),
    path("api/wagon2/fact-delta/", views.wagon2_fact_delta_api),
    path("api/wagon2/ttn-reconcile/", views.wagon2_ttn_reconcile),
]

urlpatterns += [
    path("api/v2/", ninja_api.urls),
    path("api/v1/warehouse/etazon/action/", views.api_warehouse_etazon_action, name="api_warehouse_etazon_action"),
    path("api/v1/warehouse/etazon/inspect/", views.api_warehouse_etazon_inspect, name="api_warehouse_etazon_inspect"),
    path("fm/p/", views.fm_projection_set_view, name="fm_projection_set"),
    path("bot/photo-stream/", views.bot_photo_stream_view, name="bot_photo_stream"),
    path("commercial/", views.commercial_conjuncture_view, name="commercial"),
    path("tenant/funnel/", views.tenant_funnel_cockpit, name="tenant_funnel"),
    path("api/yozhik/check/", views.api_yozhik_check, name="api_yozhik_check"),
    path("tasks/grid/", views.task_grid_view, name="task_grid"),
    path("api/v1/integration/packet/", views.api_integration_packet, name="api_integration_packet"),
    path("classic/", AdvancedConstructionControlView.as_view(), name="classic_index"),
    path("wagon/9/export-344pr/", views.export_reestr_344pr_xlsx, name="export_344pr"),
    path("modules/", views.tenant_modules_studio, name="tenant_modules"),
    path("api/fm/cube/", views.api_fm_cube, name="api_fm_cube"),
    path("market-hub/seo/", views.market_hub_seo_generator, name="market_hub_seo"),
    path("api/prep/pipeline/", views.api_prep_pipeline, name="api_prep_pipeline"),
    path("wagon/2/ttn/", views.wagon2_ttn_reconcile, name="wagon2_ttn"),
    path("docs/fm/", views.fm_standard_docs, name="fm_docs"),
    path("docs/fm/<str:field_name>/", views.fm_standard_docs, name="fm_field_doc"),
    path("vector-audit/", views.vector_audit_view, name="vector_audit"),
    path("bronetrain/", views.bronetrain_view, name="bronetrain"),
    path("partner-league/", views.partner_league_view, name="partner_league"),
    path("api/room-photo-upload/", room_photo_upload_api, name="room_photo_upload_api"),
    path("api/room-cascade-dynamics/", room_cascade_dynamics_api, name="room_cascade_dynamics_api"),
    path("api/inventory-foreman/", inventory_foreman_api, name="inventory_foreman_api"),
    path("api/project-totals/", project_totals_and_analogs_api, name="project_totals_api"),
    path("operation-memo/export/", operation_memo_export_view, name="operation_memo_export"),
    path("new-client/", new_client_wizard_view, name="new_client"),
    path("id-registry/export/", id_registry_export_view, name="id_registry_export"),
    path("api/object-passport/", save_object_passport_view, name="save_object_passport"),
    path("pomeshchenie/<str:room_code>/", room_passport_view, name="room_passport"),
    path("stock-movement/create/", stock_movement_create_view, name="stock_movement_create"),
    path("stock-movement/<int:movement_id>/status/", stock_movement_status_view, name="stock_movement_status"),
    path("stock-movement/<int:movement_id>/print/", stock_movement_print_view, name="stock_movement_print"),
    path('legacy/dup-2/root/', AdvancedConstructionControlView.as_view(), name="legacy_dup_2_root"),
    path('dashboard/', AdvancedConstructionControlView.as_view(), name='dashboard'),
    path('api/tracker-search/', TrackerSearchAPIView.as_view(), name='tracker_search'),
    path('api/purchase-requests/', PurchaseRequestAPIView.as_view(), name='purchase_requests'),
    path('api/parse-trigger/', parse_trigger, name='parse_trigger'),
    path('export/staff-excel/', export_staff_excel_view, name='export_staff_excel'),
    path('export/customer-gpr/', export_customer_gpr_view, name='export_customer_gpr'),
    path('export/aosr/', export_aosr_docx_view, name='export_aosr'),
    path('mark-passport/', mark_passport_view, name='mark_passport'),
    path("export-dynamic-table/", export_dynamic_table_view, name="export_dynamic_table"),
    path("marka/<path:slug>/", views.mark_passport_seo_alias_view, name="mark_passport_seo_alias"),
    path("api/search-async/", views.async_search_api_view, name="async_search_api"),
    path("photo-1c-hub/", views.photo_1c_hub_view, name="photo_1c_hub"),
    path("photo-1c-hub/<int:pk>/accept/", views.photo_1c_accept_view, name="photo_1c_accept"),
    path("photo-1c-hub/<int:pk>/export/<str:fmt>/", views.photo_1c_export_view, name="photo_1c_export")
]




from storage_control.maneuver_gatekeeper import turtle_geometry_audit_view
urlpatterns += [path("turtle-audit/", turtle_geometry_audit_view)]


from storage_control.maneuver_gatekeeper import e2e_stream_view
urlpatterns += [path("e2e-flow/", e2e_stream_view)]

from storage_control.maneuver_gatekeeper import public_intake_view
urlpatterns += [path('intake/', public_intake_view)]

from storage_control.maneuver_gatekeeper import public_intake_view
urlpatterns += [path("legacy/dup-3/intake/", public_intake_view)]

from storage_control.maneuver_gatekeeper import manager_project_cockpit_view
urlpatterns += [path("manager-project/", manager_project_cockpit_view)]

from storage_control.staff_auth_gate import staff_login_view, staff_logout_view
urlpatterns += [path("staff-login/", staff_login_view), path("staff-logout/", staff_logout_view)]

from storage_control.site_issue_resolver import site_issue_resolver_view
urlpatterns += [path("site-issues/", site_issue_resolver_view)]

from storage_control.eternity_search import eternity_portal_view
urlpatterns += [path("eternity/", eternity_portal_view)]

from storage_control.client_return_pack import client_return_pack_view
urlpatterns += [path("client/<int:profile_id>/proposal/", client_return_pack_view)]
from storage_control.seo_blog_bridge import seo_blog_article_view, seo_blog_index_view, seo_blog_sitemap_view
urlpatterns += [path("blog/", seo_blog_index_view), path("blog/sitemap.xml", seo_blog_sitemap_view), path("blog/<slug:slug>/", seo_blog_article_view)]
from storage_control.db_assets import db_ui_asset_view
urlpatterns += [path("assets/db/<str:asset_name>", db_ui_asset_view)]
from django.views.generic import RedirectView
urlpatterns += [path("prorab-cabinet/", RedirectView.as_view(url="/wagon/3/", permanent=False))]
from storage_control.db_assets import pwa_manifest_view, pwa_sw_view
urlpatterns += [path("manifest.webmanifest", pwa_manifest_view), path("sw.js", pwa_sw_view)
]
