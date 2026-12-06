from django.test import TestCase, Client
from storage_control.services.canonical_spec_sanitizer import sanitize_spec_item

class PricingAndUnitsGuardTests(TestCase):
    def test_cable_duct_50x50_converts_meters_to_2m_sticks(self):
        ok, nm, q, u = sanitize_spec_item("Короб 50x50", 5.5, "м")
        self.assertTrue(ok)
        self.assertEqual(u, "шт.")
        self.assertEqual(q, 3.0)

    def test_broken_comma_and_prefix_glued_rows_rejected(self):
        for bad in ("Труба гофр. d20 0,", "5-15-2Труба гофр. d20 0,"):
            ok, _, _, _ = sanitize_spec_item(bad, 0.5, "м")
            self.assertFalse(ok)

    def test_partner_league_kp_recalc_present(self):
        resp = Client().get("/partner-league/")
        self.assertEqual(resp.status_code, 200)
        self.assertIn("recalcKP()", resp.content.decode("utf-8"))
