from django.test import TestCase
from storage_control.services.engineering_ontology import classify_engineering_line

class EngineeringOntologyTests(TestCase):
    def test_ontology_extracts_true_qty_and_blocks_gost_note_noise(self):
        self.assertIsNone(classify_engineering_line("\u0447\u0430\u0441\u0442\u0438 \u0441\u0442\u0435\u043a\u043b\u043e\u043f\u0430\u043a\u0435\u0442\u0430 \u043f\u0440\u0438\u043d\u0438\u043c\u0430\u0435\u0442\u0441\u044f \u0441\u043e\u0433\u043b\u0430\u0441\u043d\u043e \u0413\u041e\u0421\u0422 30674-2023: R0,\u043f\u0440 > 0,8   2,00"))
        d = classify_engineering_line("\u0414-4 \u0413\u041e\u0421\u0422 \u0420 57327-2016 \u0414\u041f\u0421\u041e 02 2100x900 EI60   2")
        self.assertEqual(d["mark"], "\u0414-4")
        self.assertEqual(d["qty"], 2.0)
        self.assertEqual(d["discipline"], "doors_windows")
        p = classify_engineering_line("\u041f\u0420-16 \u041f\u0435\u0440\u0435\u043c\u044b\u0447\u043a\u0430 2\u041f\u0411 16-2 \u043f\u0440\u043e\u0435\u043c 1300   5")
        self.assertEqual(p["qty"], 5.0)
        self.assertEqual(p["discipline"], "masonry_lintels")
