from django.test import TestCase
from storage_control.models import PurchaseRequest
from storage_control.services.tome_sense_analyzer import analyze_tome_first_sense

class TomeSenseAndDynamicSHTests(TestCase):
    def test_genplan_single_pdf_produces_foreman_sense_and_sh_summary(self):
        DocM = PurchaseRequest._meta.get_field("document").related_model
        PageM = DocM._meta.get_field("pages").related_model
        d = DocM.objects.create(title="01-24.0454-Р-ГП.pdf")
        PageM.objects.create(document=d, page_number=6, text="Тип 1 810,00 599,40 Выпуск К1-1 Ø110 71:30:030916:1157")
        s = analyze_tome_first_sense(d, items_count=13)
        self.assertEqual(s["code"], "ГП")
        self.assertTrue(any("810,00" in a for a in s["anchors"]))
