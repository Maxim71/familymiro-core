from django.test import TestCase
from storage_control.models import PurchaseRequest
from storage_control.services.yozhik_auto_healer import auto_heal_document

class YozhikAutoHealerTests(TestCase):
    def test_auto_healer_cleans_and_deduplicates_tome_autonomously(self):
        DocM = PurchaseRequest._meta.get_field("document").related_model
        d = DocM.objects.create(title="AUTO-HEAL-TEST.pdf")
        PurchaseRequest.objects.create(document=d, material_name="Расход воздуха", required_qty=6, deficit_qty=6, unit="м")
        PurchaseRequest.objects.create(document=d, material_name="Краска (RAL 7006/", required_qty=45, deficit_qty=45, unit="м2")
        PurchaseRequest.objects.create(document=d, material_name="Кабель КГВВнг 3x1,5", required_qty=10, deficit_qty=10, unit="м")
        PurchaseRequest.objects.create(document=d, material_name="Кабель КГВВнг 3х1,5", required_qty=10, deficit_qty=10, unit="м")
        auto_heal_document(d.id, force=True)
        rows = list(PurchaseRequest.objects.filter(document=d))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0].material_name, "Кабель КГВВнг 3х1,5")
