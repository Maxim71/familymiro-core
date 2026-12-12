from django.test import TestCase
from storage_control.models import PurchaseRequest
from storage_control.services.jsonld_finishing_processor import build_finishing_jsonld_package

class TurtleNinjaPoolsTests(TestCase):
    def test_turtle_assigns_red_revision_and_blue_node_pools(self):
        DocM = PurchaseRequest._meta.get_field("document").related_model
        d = DocM.objects.create(title="02-24.0454-AR0.pdf")
        PurchaseRequest.objects.create(document=d, material_name="\u0414\u0432\u0435\u0440\u044c \u0414\u0422-1 2540x1640", required_qty=1, deficit_qty=1, unit="\u0448\u0442.")
        PurchaseRequest.objects.create(document=d, material_name="\u0423\u0433\u043e\u043b\u043e\u043a L50x50x5 YTONG 200\u043c\u043c", required_qty=12, deficit_qty=12, unit="\u043c")
        pkg = build_finishing_jsonld_package(d)
        colors = [p["color"] for p in pkg["fm:ninjaPools"]]
        self.assertIn("#ef4444", colors)
        self.assertIn("#0ea5e9", colors)
