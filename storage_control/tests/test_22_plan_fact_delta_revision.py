from django.test import TestCase
from storage_control.models import PurchaseRequest
from storage_control.services.jsonld_finishing_processor import build_finishing_jsonld_package

class PlanFactDeltaRevisionTests(TestCase):
    def test_plaster_monolith_deviation_creates_delta_and_revision(self):
        DocM = PurchaseRequest._meta.get_field("document").related_model
        d = DocM.objects.create(title="02-24.0454-AR0.pdf")
        it = PurchaseRequest.objects.create(
            document=d,
            material_name="\u0428\u0442\u0443\u043a\u0430\u0442\u0443\u0440\u043a\u0430 \u0433\u0438\u043f\u0441\u043e\u0432\u0430\u044f 15\u043c\u043c",
            required_qty=10.0,
            fact_qty=21.3,
            delta_reason="\u041f\u043e\u0433\u0440\u0435\u0448\u043d\u043e\u0441\u0442\u044c \u0433\u0435\u043e\u043c\u0435\u0442\u0440\u0438\u0438 \u043c\u043e\u043d\u043e\u043b\u0438\u0442\u0430 (32\u043c\u043c)",
            revision="v1.1",
            is_approved=True,
            deficit_qty=10.0,
            unit="\u0442",
        )
        self.assertEqual(it.delta_qty, 11.3)
        pkg = build_finishing_jsonld_package(d)
        c0 = pkg["fm:characteristics"][0]
        self.assertEqual(c0["fm:planQty"], 10.0)
        self.assertEqual(c0["fm:factQty"], 21.3)
        self.assertEqual(c0["fm:deltaQty"], 11.3)
        self.assertEqual(c0["fm:revision"], "v1.1")
        self.assertTrue(c0["fm:isApproved"])
