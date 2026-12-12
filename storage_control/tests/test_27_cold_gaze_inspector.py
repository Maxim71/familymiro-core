from django.test import TestCase
from storage_control.services.cold_gaze_inspector import build_cold_gaze_card

class ColdGazeInspectorTests(TestCase):
    def test_cold_gaze_builds_visual_reference_for_sleeve_and_door(self):
        c1 = build_cold_gaze_card("\u0413\u04213 \u2014 \u0413\u0438\u043b\u044c\u0437\u0430 \u0441\u0442\u0430\u043b\u044c\u043d\u0430\u044f")
        self.assertIn("<svg", c1["svg"])
        c2 = build_cold_gaze_card("\u0414\u0432\u0435\u0440\u044c \u0414-4 2100x900 EI60")
        self.assertEqual(c2["dims"], "2100x900")
