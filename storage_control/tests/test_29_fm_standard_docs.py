from django.test import TestCase
from storage_control.services.jsonld_finishing_processor import FM_SCHEMA_DOCS

class FmStandardDocsTests(TestCase):
    def test_all_5_fm_fields_have_live_doc_pages_and_mit_license(self):
        for field in ("agents", "eventFeed", "characteristics", "cost", "deadline"):
            self.assertIn(field, FM_SCHEMA_DOCS)
            resp = self.client.get(f"/docs/fm/{field}/")
            self.assertEqual(resp.status_code, 200)
            self.assertContains(resp, "MIT")
