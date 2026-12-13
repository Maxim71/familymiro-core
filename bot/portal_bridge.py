import os, sys, uuid, django
os.environ["DJANGO_ALLOW_ASYNC_UNSAFE"] = "true"

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")
django.setup()

from storage_control.models import PurchaseRequest
from storage_control.services.assistant_copilot import ask_builder_copilot
from storage_control.services.photo_stream_judge import archive_and_judge_site_photo
from storage_control.services.commercial_matrix import build_commercial_matrix
from storage_control.services.engineering_ontology import classify_engineering_line
from storage_control.services.sokol_quality_sanitizer import classify_sokol_noise

def process_tg_pdf(user_id: int, filename: str, pdf_bytes: bytes) -> tuple[str, bytes, str]:
    os.makedirs(os.path.join("media", "tg_uploads", str(user_id)), exist_ok=True)
    save_path = os.path.join("media", "tg_uploads", str(user_id), filename)
    with open(save_path, "wb") as f:
        f.write(pdf_bytes)

    # Extract text from PDF via pypdf
    extracted_lines = []
    try:
        from pypdf import PdfReader
        import io
        reader = PdfReader(io.BytesIO(pdf_bytes))
        for page in reader.pages[:25]:
            extracted_lines.extend((page.extract_text() or "").splitlines())
    except Exception:
        pass

    DocM = PurchaseRequest._meta.get_field("document").related_model
    doc = DocM.objects.create(title=f"[TG-{user_id}] {filename}")
    added = 0
    for ln in extracted_lines:
        parsed = classify_engineering_line(ln)
        if not parsed:
            continue
        ok, _ = classify_sokol_noise(parsed["name"])
        if not ok:
            continue
        PurchaseRequest.objects.create(
            document=doc,
            material_name=parsed["name"],
            required_qty=parsed["qty"],
            deficit_qty=parsed["qty"],
            unit=parsed["unit"],
        )
        added += 1

    rows = build_commercial_matrix(doc)
    total_kp = round(sum(r["kp_total"] for r in rows), 2)
    csv_lines = ["???????;???-??;??.;????? ?????;??????? ???.;???? ??;????? ??"]
    for r in rows:
        csv_lines.append(f"{r['material']};{r['qty']};{r['unit']};{r['work_class']};{r['buy_price']};{r['kp_unit_price']};{r['kp_total']}")
    csv_bytes = "\n".join(csv_lines).encode("utf-8-sig")

    summary = (
        f"\u2705 PDF ?????????: {filename}\n"
        f"\U0001f4ca ??????? ?????? ???????: {added} ??.\n"
        f"\U0001f4b0 ?????? ?? (? ???????????? 3 ???????): {total_kp:,.2f} ???.\n"
        f"\U0001f4ce ??????? ????? ? ?? ??????????? ?????? ????!"
    )
    return summary, csv_bytes, f"Smeta_KP_{filename}.csv"

def process_tg_text(text: str) -> str:
    res = ask_builder_copilot(None, text)
    return (
        f"{res['reply']}\n\n"
        f"\U0001f4c4 ??????? ???? ????? PDF-?????? ??? ???????????? ? ? ?? 10 ?????? ???????? ????? ??, ??????? ? ????? ??????? Excel/CSV!"
    )

def process_tg_photo(filename: str, caption: str, raw_bytes: bytes) -> str:
    res = archive_and_judge_site_photo(None, filename, caption, raw_bytes)
    icon = "\u2705" if res["accepted"] else "\U0001f6ab"
    return f"{icon} {res['bot_reply']}\n\U0001f477 {res['brigade_next']}"
