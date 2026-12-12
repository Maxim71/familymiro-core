from django.test import TestCase
from storage_control.models import PurchaseRequest
from storage_control.services.pipeline_gatekeeper import evaluate_wagon_gates

class StrictWagonOrderGatekeeperTests(TestCase):
    def test_blocks_wagon9_aosr_until_wagon2_warehouse_accepts_material(self):
        DocM = PurchaseRequest._meta.get_field("document").related_model
        d = DocM.objects.create(title="NEW-CLIENT-AR0.pdf")
        it = PurchaseRequest.objects.create(document=d, material_name="\u0414-4 \u0414\u0432\u0435\u0440\u044c EI60", required_qty=2, deficit_qty=2, unit="\u0448\u0442.")
        g_before = evaluate_wagon_gates(d)
        self.assertFalse(g_before["warehouse_accepted"])
        self.assertFalse(g_before["aosr_unlocked"])
        self.assertEqual(g_before["current_step"], 2)
        if hasattr(it, "fact_qty"):
            it.fact_qty = 2
            it.save()
            g_after = evaluate_wagon_gates(d)
            self.assertTrue(g_after["warehouse_accepted"])
            self.assertTrue(g_after["aosr_unlocked"])
