from django.test import TestCase
from storage_control.models import PurchaseRequest
from storage_control.services.fact_cross_linker import build_cross_fact_chain

class CrossFactDependencyTests(TestCase):
    def test_facts_cross_link_from_intake_to_room_laying_and_aosr_344pr(self):
        DocM = PurchaseRequest._meta.get_field("document").related_model
        d = DocM.objects.create(title="02-24.0454-\u0410\u04200.pdf")
        PurchaseRequest.objects.create(document=d, material_name="\u0414-4 \u0414\u0432\u0435\u0440\u044c EI60", required_qty=2, deficit_qty=2, unit="\u0448\u0442.")
        chain = build_cross_fact_chain(d)
        self.assertEqual(len(chain), 1)
        self.assertTrue(chain[0]["chain_verified"])
        self.assertIn("urn:fm:fact:intake:", chain[0]["intake_ref"])
        self.assertIn("urn:fm:fact:aosr:", chain[0]["aosr_ref"])
