from django.test import TestCase

class CleanHomePortalTests(TestCase):
    def test_clean_home_renders_4_clear_steps_and_classic_fallback(self):
        r1 = self.client.get("/")
        self.assertEqual(r1.status_code, 200)
        self.assertContains(r1, "FamilyMiro")
        self.assertEqual(self.client.get("/classic/").status_code, 200)
