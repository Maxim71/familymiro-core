from django.test import TestCase
from storage_control.models import PurchaseRequest
from storage_control.services.jsonld_finishing_processor import build_finishing_jsonld_package, query_assistant_bot

class JsonLdGraphBotAndWagon2Tests(TestCase):
    def test_node_ids_howtostep_assistant_bot_and_qc_checklist(self):
        DocM = PurchaseRequest._meta.get_field("document").related_model
        d = DocM.objects.create(title="02-24.0454-AR0.pdf")
        PurchaseRequest.objects.create(document=d, material_name="\u0414\u0432\u0435\u0440\u044c \u0414-4 2100x900 EI60 \u0413\u041e\u0421\u0422 \u0420 57327-2016", required_qty=2, deficit_qty=2, unit="\u0448\u0442.")
        pkg = build_finishing_jsonld_package(d)
        self.assertEqual(pkg["@type"], "HowTo")
        self.assertEqual(pkg["step"][0]["@type"], "HowToStep")
        self.assertIn("EI60", pkg["fm:wagon2QcChecklist"][0]["qc_rule"])
        self.assertEqual(len(query_assistant_bot(d, "\u0414-4")["matched_items"]), 1)
