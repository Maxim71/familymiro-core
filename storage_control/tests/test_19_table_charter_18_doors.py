from django.test import TestCase
from storage_control.models import PurchaseRequest
from storage_control.services.table_charter import extract_doors_by_charter

class TableCharterPrecisionTests(TestCase):
    def test_charter_extracts_all_9_door_marks_totaling_18_units(self):
        DocM = PurchaseRequest._meta.get_field("document").related_model
        PageM = DocM._meta.get_field("pages").related_model
        d = DocM.objects.create(title="CHARTER-AR0.pdf")
        sheet10_text = (
            "Спецификация дверных блоков подвала\n"
            "Д-1 ГОСТ 475-2016 ДВ1 2100 1050 3 3\n"
            "Д-4 ГОСТ Р 57327-2016 ДПСО 02 EI60 2100 1540 2 2\n"
            "Д-4.1 ГОСТ Р 57327-2016 ДПСО 02 EI60 2100 1540 1 1\n"
            "Д-7 ГОСТ Р 57327-2016 ДПС 01 EI30 2100 1050 3 3\n"
            "Д-7.1 ГОСТ Р 57327-2016 ДПС 01 EI30 2100 1050 3 3\n"
            "Д-10 ГОСТ Р 57327-2016 ДПС 02 EI30 2100 1540 3 3\n"
            "ДТ-1 Техническая дверь 1320 1640 1 1\n"
            "ДТ-2 Техническая дверь 1320 840 1 1\n"
            "Дус Техническая дверь 1375 650 1 1"
        )
        PageM.objects.create(document=d, page_number=10, text=sheet10_text)
        rows, total = extract_doors_by_charter(d)
        self.assertEqual(len(rows), 9)
        self.assertEqual(total, 18)
