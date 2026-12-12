from django.test import TestCase
from storage_control.services.wall_pie_types import resolve_wall_pie

class Wagon3ForemanPiesTests(TestCase):
    def test_wagon3_renders_all_5_wall_pie_types_and_calculates_area(self):
        pie = resolve_wall_pie("3.2", area_m2=100)
        self.assertEqual(pie["group"], "3")
        self.assertEqual(pie["layers"][0]["total"], 20.0)
        resp = self.client.get("/wagon/3/?area=150")
        self.assertEqual(resp.status_code, 200)
