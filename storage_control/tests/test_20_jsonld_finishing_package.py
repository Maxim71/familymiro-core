from django.test import TestCase
from storage_control.models import PurchaseRequest
from storage_control.services.jsonld_finishing_processor import build_finishing_jsonld_package

class JsonLdFinishingPackageTests(TestCase):
    def test_jsonld_excludes_mep_and_includes_4_agents_and_schedule(self):
        DocM = PurchaseRequest._meta.get_field("document").related_model
        d = DocM.objects.create(title="02-24.0454-AR0.pdf")
        PurchaseRequest.objects.create(document=d, material_name="\u0414\u0432\u0435\u0440\u044c \u0414-4 EI60", required_qty=2, deficit_qty=2, unit="\u0448\u0442.")
        PurchaseRequest.objects.create(document=d, material_name="\u0412\u043e\u0437\u0434\u0443\u0445\u043e\u0432\u043e\u0434 \u043e\u0446\u0438\u043d\u043a\u043e\u0432\u0430\u043d\u043d\u044b\u0439", required_qty=50, deficit_qty=50, unit="\u043c2")
        pkg = build_finishing_jsonld_package(d)
        self.assertTrue(pkg["fm:excludeEngineeringNetworks"])
        self.assertEqual(len(pkg["fm:agents"]), 4)
        self.assertEqual(len(pkg["fm:installationSchedule"]), 4)
        self.assertEqual(len(pkg["fm:characteristics"]), 1)
