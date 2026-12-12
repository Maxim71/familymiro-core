from django.test import TestCase
from storage_control.models import PurchaseRequest
from storage_control.services.tenant_funnel_engine import register_tenant_schema, build_funnel_and_auto_react

class TenantFunnelAutoUnlockTests(TestCase):
    def test_creates_tenant_schema_and_auto_unlocks_on_accept(self):
        sch = register_tenant_schema("StroyGarant")
        self.assertTrue(sch["tenant_id"].startswith("tenant_"))
        DocM = PurchaseRequest._meta.get_field("document").related_model
        d = DocM.objects.create(title="FUNNEL-AR0.pdf")
        PurchaseRequest.objects.create(document=d, material_name="D-4 EI60", required_qty=2, deficit_qty=2, unit="pcs")
        st1 = build_funnel_and_auto_react(d, tenant_id=sch["tenant_id"], accept_now=False)
        self.assertTrue(st1["stop_lock_active"])
        st2 = build_funnel_and_auto_react(d, tenant_id=sch["tenant_id"], accept_now=True)
        self.assertFalse(st2["stop_lock_active"])
        self.assertTrue(st2["sokol_watching"])
