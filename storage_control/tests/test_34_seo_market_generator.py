from django.test import TestCase
from storage_control.services.seo_market_generator import generate_seo_product_card

class SeoMarketGeneratorTests(TestCase):
    def test_generates_seo_card_filters_recommendations_and_schema_org(self):
        card = generate_seo_product_card("\u0414-4 \u0414\u0432\u0435\u0440\u044c \u043f\u0440\u043e\u0442\u0438\u0432\u043e\u043f\u043e\u0436\u0430\u0440\u043d\u0430\u044f 2100x900 EI60", qty=2)
        self.assertEqual(card["category_slug"], "protivopozharnye-dveri-i-lyuki")
        self.assertIn("EI60", card["filters"])
        self.assertGreaterEqual(len(card["recommendations"]), 3)
        self.assertEqual(card["jsonld_product"]["@type"], "Product")
        resp = self.client.get("/market-hub/seo/")
        self.assertEqual(resp.status_code, 200)
