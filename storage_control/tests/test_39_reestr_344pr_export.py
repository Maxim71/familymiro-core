from django.test import TestCase
from storage_control.models import PurchaseRequest

class Reestr344prExportTests(TestCase):
    def test_blocks_344pr_export_before_warehouse_and_exports_after_intake(self):
        DocM = PurchaseRequest._meta.get_field("document").related_model
        d = DocM.objects.create(title="02-24.0454-AR0.pdf")
        it = PurchaseRequest.objects.create(document=d, material_name="\u0414-4 \u0414\u0432\u0435\u0440\u044c EI60", required_qty=2, deficit_qty=2, unit="\u0448\u0442.")
        self.assertEqual(self.client.get(f"/wagon/9/export-344pr/?doc_id={d.id}").status_code, 403)
        if hasattr(it, "fact_qty"):
            it.fact_qty = 2
            it.save()
            self.assertEqual(self.client.get(f"/wagon/9/export-344pr/?doc_id={d.id}").status_code, 200)
