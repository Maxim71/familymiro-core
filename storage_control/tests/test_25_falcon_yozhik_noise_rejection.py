from django.test import TestCase
from storage_control.services.canonical_spec_sanitizer import is_prose_or_fragment

class FalconYozhikNoiseRejectionTests(TestCase):
    def test_rejects_drawing_notes_and_broken_fragments(self):
        for bad in [
            "\u041a\u0430\u0431\u0435\u043b\u0438 \u043f\u0440\u043e\u043a\u043b\u0430\u0434\u044b\u0432\u0430\u044e\u0442\u0441\u044f \u0432 \u0442\u0440\u0430\u043d\u0448\u0435\u0435 \u043d\u0430 \u0433\u043b\u0443\u0431\u0438\u043d\u0435",
            "\u0433\u043b. -0.8 \u0434\u043e",
            "\u0420\u0422\u041f \u2116",
            "\u043a\u043c0,",
            "\u0422\u0440\u0443\u0431\u0430 \u041f\u041d\u0414/\u041f\u0412\u0414 \u00d8110 \u043c\u043c L=",
        ]:
            self.assertTrue(is_prose_or_fragment(bad), bad)
        self.assertFalse(is_prose_or_fragment("\u0414\u0432\u0435\u0440\u044c \u0414-4 2100x900 EI60"))
