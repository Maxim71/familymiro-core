from django.test import TestCase
from storage_control.services.celery_prep_pipeline import run_independent_prep_pipeline

class CeleryPrepPipelineTests(TestCase):
    def test_independent_steps_e5_tfidf_and_llm_cost_routing(self):
        from storage_control.services.celery_prep_pipeline import run_independent_prep_pipeline
        catalog = [{"name": "\u0414-4 \u0414\u0432\u0435\u0440\u044c \u043f\u0440\u043e\u0442\u0438\u0432\u043e\u043f\u043e\u0436\u0430\u0440\u043d\u0430\u044f EI60"}]
        raw = "\u0414-4 \u0414\u0432\u0435\u0440\u044c \u043f\u0440\u043e\u0442\u0438\u0432\u043e\u043f\u043e\u0436\u0430\u0440\u043d\u0430\u044f 2100x900 EI60 2\n\u0421\u043b\u043e\u0436\u043d\u044b\u0439 \u043d\u0435\u0442\u0438\u043f\u043e\u0432\u043e\u0439 \u0443\u0437\u0435\u043b 3"
        out = run_independent_prep_pipeline("DWG", raw, catalog=catalog)
        self.assertEqual(len(out["steps"]), 3)
        self.assertEqual(out["result"][0]["llm_route"], "FAST_LOCAL_ONTOLOGY")
        self.assertEqual(out["result"][1]["llm_route"], "EXPENSIVE_LLM_ESCALATION")
