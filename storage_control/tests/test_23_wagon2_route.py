from django.test import TestCase

class Wagon2RouteTests(TestCase):
    def test_wagon2_renders_200(self):
        resp = self.client.get("/wagon/2/")
        self.assertEqual(resp.status_code, 200)
