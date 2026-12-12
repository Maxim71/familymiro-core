from django.test import TestCase
from storage_control.models import PurchaseRequest
from storage_control.services.ttn_reconciler import reconcile_ttn_lines

class TtnReconcilerTests(TestCase):
    def test_ttn_reranker_matches_project_door_and_flags_oversort(self):
        DocM = PurchaseRequest._meta.get_field("document").related_model
        d = DocM.objects.create(title="TTN-TEST.pdf")
        PurchaseRequest.objects.create(document=d, material_name="\u0414-4 \u0414\u0432\u0435\u0440\u044c \u043f\u0440\u043e\u0442\u0438\u0432\u043e\u043f\u043e\u0436\u0430\u0440\u043d\u0430\u044f EI60", required_qty=2, deficit_qty=2, unit="\u0448\u0442.")
        res = reconcile_ttn_lines(d, "\u0414\u0432\u0435\u0440\u044c \u043f\u0440\u043e\u0442\u0438\u0432\u043e\u043f\u043e\u0436\u0430\u0440\u043d\u0430\u044f \u0414-4 EI60 - 2\n\u041a\u0440\u0430\u043d \u0448\u0430\u0440\u043e\u0432\u044b\u0439 DN50 - 5")
        self.assertEqual(res[0]["status"], "OK")
        self.assertIn("\u041f\u0435\u0440\u0435\u0441\u043e\u0440\u0442", res[1]["status"])
