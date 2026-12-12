from django.test import TestCase
from storage_control.models import PurchaseRequest
from storage_control.services.aosr_generator import build_full_cube_api_payload

class Wagon9AosrAndCubeApiTests(TestCase):
    def test_generates_aosr_acts_and_full_cube_jsonld_api(self):
        DocM = PurchaseRequest._meta.get_field("document").related_model
        d = DocM.objects.create(title="AOSR-TEST.pdf")
        PurchaseRequest.objects.create(document=d, material_name="\u0414-4 \u0414\u0432\u0435\u0440\u044c EI60", required_qty=2, deficit_qty=2, unit="\u0448\u0442.")
        payload = build_full_cube_api_payload(d)
        self.assertEqual(payload["aosrSummary"]["totalActs"], 1)
        self.assertEqual(len(payload["faces"]), 4)
        self.assertEqual(self.client.get(f"/wagon/9/aosr/?doc_id={d.id}").status_code, 200)
        self.assertEqual(self.client.get(f"/api/fm/cube/?doc_id={d.id}").status_code, 200)
