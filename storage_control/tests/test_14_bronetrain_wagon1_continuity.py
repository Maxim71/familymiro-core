from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase
from storage_control.models import PurchaseRequest

class BronetrainWagon1ContinuityTests(TestCase):
    def test_wagon1_links_continue_seamlessly_to_kp_id_ks2_and_map(self):
        c = Client()
        c.get("/wagon/1/?new_client=1&project=25.0888&client=ContinuityTest")
        pdf = SimpleUploadedFile("CONTINUITY-TOME-01.pdf", b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF", content_type="application/pdf")
        c.post("/api/wagon1/upload-sse/", {"pdf_file": pdf})

        DocM = PurchaseRequest._meta.get_field("document").related_model
        doc = DocM.objects.filter(title="CONTINUITY-TOME-01.pdf").first()
        self.assertIsNotNone(doc)

        w1_html = c.get("/wagon/1/").content.decode("utf-8")
        for expected_link in (
            "/bronetrain/",
            f"/partner-league/?doc_id={doc.id}",
            f"/executive-summary/?doc_id={doc.id}",
            f"/ks2-ks3/?doc_id={doc.id}",
        ):
            self.assertIn(expected_link, w1_html)
            resp = c.get(expected_link)
            self.assertEqual(resp.status_code, 200, f"Broken link from Wagon 1: {expected_link}")
