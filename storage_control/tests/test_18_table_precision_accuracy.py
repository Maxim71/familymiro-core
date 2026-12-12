from django.test import TestCase
from storage_control.models import PurchaseRequest
from storage_control.services.spec_grouper import deep_scan_missed_pages

class TablePrecisionAccuracyTests(TestCase):
    def test_multiline_doors_and_lintel_right_column_quantity_accuracy(self):
        DocM = PurchaseRequest._meta.get_field("document").related_model
        PageM = DocM._meta.get_field("pages").related_model
        d = DocM.objects.create(title="PRECISION-AR0.pdf")
        PageM.objects.create(
            document=d, page_number=4,
            text="Ведомость заполнения дверных проемов\nД-1 Дверь металлическая 2100х1000 4\nД-4.1 Дверь противопожарная 2100х1300 2\nД-10 Дверь внутренняя 2100х900 3"
        )
        PageM.objects.create(
            document=d, page_number=5,
            text="ПР-16 L 70х5 ГОСТ 8509-93 L=1550 - 2 шт -50х5 ГОСТ 103-2006 - 4 шт 5 В кладке"
        )
        PurchaseRequest.objects.create(document=d, material_name="ПР-16 L 70х5 ГОСТ 8509-93 L=1550", required_qty=2.0, deficit_qty=2.0, unit="шт.")
        deep_scan_missed_pages(d)
        d1 = PurchaseRequest.objects.filter(document=d, material_name__istartswith="Дверь Д-1 ").first()
        pr16 = PurchaseRequest.objects.filter(document=d, material_name__istartswith="ПР-16 ").first()
        self.assertIsNotNone(d1)
        self.assertEqual(float(d1.required_qty), 4.0)
        self.assertEqual(float(pr16.required_qty), 5.0)
