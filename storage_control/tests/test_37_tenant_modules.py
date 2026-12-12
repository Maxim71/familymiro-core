from django.test import TestCase
from storage_control.services.tenant_modules import predict_tenant_modules

class TenantModulesTests(TestCase):
    def test_predicts_and_toggles_client_modules_on_demand(self):
        by_key = {m["key"]: m for m in predict_tenant_modules("02-24.0454-AR0.pdf")}
        self.assertTrue(by_key["wagon3_pies"]["enabled"])
        self.assertFalse(by_key["market_seo"]["enabled"])
        self.assertEqual(self.client.get("/modules/").status_code, 200)
