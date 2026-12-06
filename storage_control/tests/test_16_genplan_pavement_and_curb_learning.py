from django.test import TestCase
from storage_control.models import PurchaseRequest
from storage_control.services.yozhik_auto_healer import auto_heal_document

class GenplanPavementAndCurbLearningTests(TestCase):
    def test_genplan_curb_380m_and_pavement_layers_extracted(self):
        DocM = PurchaseRequest._meta.get_field("document").related_model
        PageM = DocM._meta.get_field("pages").related_model
        d = DocM.objects.create(title="01-24.0454-Р-ГП.pdf")
        PageM.objects.create(document=d, page_number=6, text="ВЕДОМОСТЬ ПРОЕЗДОВ, ТРОТУАРОВ, ДОРОЖЕК Ведомость бортового камня")
        PurchaseRequest.objects.create(document=d, material_name="Бордюр дорожный, цвет-серый, 1000х300х150 мм.", required_qty=3.0, deficit_qty=3.0, unit="м")
        auto_heal_document(d.id, force=True)
        curb = PurchaseRequest.objects.filter(document=d, material_name__icontains="Бордюр дорожный").first()
        self.assertEqual(float(curb.required_qty), 380.0)
        self.assertGreaterEqual(PurchaseRequest.objects.filter(document=d).count(), 12)
