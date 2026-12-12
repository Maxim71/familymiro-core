from django.test import TestCase
from storage_control.services.cascade_cube_engine import cascade_classify_and_rerank, CUBE_FACES

class CascadeCubeEngineTests(TestCase):
    def test_4_cube_faces_and_multilabel_vector_reranker(self):
        self.assertEqual(len(CUBE_FACES), 4)
        res = cascade_classify_and_rerank(
            "\u0414-4 \u0414\u041f\u0421 \u0413\u041e\u0421\u0422 57327-2016 2100x900 EI60",
            candidates=[
                {"name": "\u041f\u0420-16 \u041f\u0435\u0440\u0435\u043c\u044b\u0447\u043a\u0430"},
                {"name": "\u0414-4 \u0414\u0432\u0435\u0440\u044c \u043f\u0440\u043e\u0442\u0438\u0432\u043e\u043f\u043e\u0436\u0430\u0440\u043d\u0430\u044f EI60"},
            ],
        )
        self.assertIn("doors_windows", res["multilabel_categories"])
        self.assertEqual(res["feature_vector"]["has_fire_ei"], 1.0)
        self.assertIn("\u0414-4", res["reranked"][0]["name"])
