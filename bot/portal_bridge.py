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

    from storage_control.services.wagon_dispatcher import enqueue_wagon_run
    enqueue_wagon_run(doc_id=doc.id, source="telegram", tg_user_id=user_id)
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



def client_onboarding_reply(text: str, user_id: int = 0) -> str:
    low = (text or "").lower().strip()
    if low.startswith("/start") and ("client" in low or "dom" in low or "house" in low):
        return (
            "\U0001f994 \u0417\u0434\u0440\u0430\u0432\u0441\u0442\u0432\u0443\u0439\u0442\u0435! \u042f \u0401\u0436\u0438\u043a \u2014 \u043f\u043e\u043c\u043e\u0449\u043d\u0438\u043a \u043f\u043e \u0432\u043d\u0443\u0442\u0440\u0435\u043d\u043d\u0435\u0439 \u043e\u0442\u0434\u0435\u043b\u043a\u0435 \u0432\u0430\u0448\u0435\u0433\u043e \u0434\u043e\u043c\u0430.\n\n"
            "\u041a\u0430\u043a \u043c\u044b \u0431\u0443\u0434\u0435\u043c \u0440\u0430\u0431\u043e\u0442\u0430\u0442\u044c \u2014 \u043f\u0440\u043e\u0441\u0442\u043e \u0438 \u043f\u0440\u043e\u0437\u0440\u0430\u0447\u043d\u043e:\n"
            "1. \u0421\u043a\u043e\u0440\u043e \u0441\u044e\u0434\u0430 \u043d\u0430\u0447\u043d\u0443\u0442 \u043f\u0440\u0438\u0445\u043e\u0434\u0438\u0442\u044c \u0444\u043e\u0442\u043e-\u043e\u0442\u0447\u0451\u0442\u044b \u0441 \u043e\u0431\u044a\u0435\u043a\u0442\u0430 \u043f\u043e \u043a\u0430\u0436\u0434\u043e\u043c\u0443 \u044d\u0442\u0430\u043f\u0443.\n"
            "2. \u042f \u0437\u0430\u0440\u0430\u043d\u0435\u0435 \u0443\u0442\u043e\u0447\u043d\u044e \u0443 \u0432\u0430\u0441, \u043a\u0430\u043a\u0438\u0435 \u043c\u0430\u0442\u0435\u0440\u0438\u0430\u043b\u044b \u0438 \u043e\u0442\u0434\u0435\u043b\u043a\u0443 \u0432\u044b \u043f\u0440\u0435\u0434\u043f\u043e\u0447\u0438\u0442\u0430\u0435\u0442\u0435, \u0447\u0442\u043e\u0431\u044b \u043f\u043e\u0434\u043e\u0431\u0440\u0430\u0442\u044c \u043b\u0443\u0447\u0448\u0438\u0435 \u0446\u0435\u043d\u044b.\n"
            "3. \u0412\u0441\u0435 \u043d\u0430\u043a\u043b\u0430\u0434\u043d\u044b\u0435 \u0438 \u043f\u0440\u0438\u0451\u043c\u043a\u0430 \u0431\u0443\u0434\u0443\u0442 \u043f\u043e\u0434 \u043a\u043e\u043d\u0442\u0440\u043e\u043b\u0435\u043c.\n\n"
            "\u041f\u043e\u0434\u0441\u043a\u0430\u0436\u0438\u0442\u0435 \u0432 \u0434\u0432\u0443\u0445 \u0441\u043b\u043e\u0432\u0430\u0445: \u0441 \u043a\u0430\u043a\u0438\u0445 \u043f\u043e\u043c\u0435\u0449\u0435\u043d\u0438\u0439 \u043d\u0430\u0447\u0438\u043d\u0430\u0435\u043c \u0438 \u043a\u0430\u043a\u0438\u0435 \u043c\u0430\u0442\u0435\u0440\u0438\u0430\u043b\u044b \u043d\u0440\u0430\u0432\u044f\u0442\u0441\u044f (\u043f\u043e\u043a\u0440\u0430\u0441\u043a\u0430 / \u043e\u0431\u043e\u0438 / \u043a\u0435\u0440\u0430\u043c\u043e\u0433\u0440\u0430\u043d\u0438\u0442)?"
        )
    if any(w in low for w in ("\u043f\u043e\u043a\u0440\u0430\u0441", "\u043e\u0431\u043e\u0438", "\u043f\u043b\u0438\u0442\u043a", "\u043a\u0435\u0440\u0430\u043c", "\u0448\u0442\u0443\u043a\u0430\u0442\u0443\u0440", "\u043b\u0430\u043c\u0438\u043d\u0430\u0442", "\u0434\u043e\u0441\u043a", "\u0441\u0430\u043d\u0443\u0437", "\u043a\u0443\u0445\u043d")):
        try:
            from storage_control.models import KeyChangeAuditLog
            KeyChangeAuditLog.objects.create(action="CLIENT_CONFIRMED_FINISH", canonical_key=f"TG-{user_id}", old_alias="PREFERENCES", new_alias=text[:80], scope="client_onboarding")
        except Exception:
            pass
        return (
            "\u2705 \u0417\u0430\u043f\u0438\u0441\u0430\u043b \u0432\u0430\u0448\u0438 \u043f\u043e\u0436\u0435\u043b\u0430\u043d\u0438\u044f \u043f\u043e \u043c\u0430\u0442\u0435\u0440\u0438\u0430\u043b\u0430\u043c \u0438 \u043f\u0435\u0440\u0435\u0434\u0430\u043b \u0432 \u0441\u043c\u0435\u0442\u0443 \u043f\u0440\u043e\u0440\u0430\u0431\u0443!\n"
            "\U0001f4f8 \u041a\u0430\u043a \u0442\u043e\u043b\u044c\u043a\u043e \u043d\u0430\u0447\u043d\u0443\u0442\u0441\u044f \u0440\u0430\u0431\u043e\u0442\u044b, \u0441\u044e\u0434\u0430 \u043f\u0440\u0438\u0434\u0443\u0442 \u043f\u0435\u0440\u0432\u044b\u0435 \u0444\u043e\u0442\u043e-\u043e\u0442\u0447\u0451\u0442\u044b \u0438 \u043f\u043e\u0434\u0431\u043e\u0440\u043a\u0430 \u0446\u0435\u043d \u043e\u0442 3 \u043f\u043e\u0441\u0442\u0430\u0432\u0449\u0438\u043a\u043e\u0432."
        )
    return ""

def process_tg_text(text: str) -> str:
    onb = client_onboarding_reply(text)
    if onb:
        return onb
    res = ask_builder_copilot(None, text)
    return (
        f"{res['reply']}\n\n"
        f"\U0001f4c4 ??????? ???? ????? PDF-?????? ??? ???????????? ? ? ?? 10 ?????? ???????? ????? ??, ??????? ? ????? ??????? Excel/CSV!"
    )

def process_tg_photo(filename: str, caption: str, raw_bytes: bytes) -> str:
    res = archive_and_judge_site_photo(None, filename, caption, raw_bytes)
    icon = "\u2705" if res["accepted"] else "\U0001f6ab"
    return f"{icon} {res['bot_reply']}\n\U0001f477 {res['brigade_next']}"


from storage_control.models import PortalComposerProfile

def onboard_tg_client(user_id: int, username: str, raw_text: str) -> str:
    tag = f"@tg_{user_id}"
    prof = PortalComposerProfile.objects.filter(bot_username=tag).first()
    txt = (raw_text or "").strip()
    if not prof:
        if txt.startswith("/") or len(txt) < 2:
            return (
                "\U0001f3e0 \u0414\u043e\u0431\u0440\u043e \u043f\u043e\u0436\u0430\u043b\u043e\u0432\u0430\u0442\u044c! \u042f \u043f\u043e\u043c\u043e\u0433\u0443 \u0440\u0430\u0441\u0441\u0447\u0438\u0442\u0430\u0442\u044c \u043e\u0442\u0434\u0435\u043b\u043a\u0443 \u0438 \u0441\u043e\u0431\u0440\u0430\u0442\u044c \u043f\u043b\u0430\u043d \u0432\u0430\u0448\u0435\u0433\u043e \u0434\u043e\u043c\u0430.\n"
                "\u041d\u0430\u043f\u0438\u0448\u0438\u0442\u0435 \u0432 \u043e\u0434\u043d\u043e\u0439 \u0441\u0442\u0440\u043e\u043a\u0435: <b>\u0412\u0430\u0448\u0435 \u0438\u043c\u044f \u0438 \u043d\u0430\u0437\u0432\u0430\u043d\u0438\u0435 \u0434\u043e\u043c\u0430 / \u043f\u043b\u043e\u0449\u0430\u0434\u044c</b> (\u043d\u0430\u043f\u0440\u0438\u043c\u0435\u0440: <i>\u0410\u043b\u0435\u043a\u0441\u0435\u0439, \u0414\u043e\u043c \u0432 \u0418\u0441\u0442\u0440\u0435 90 \u043c2</i>)."
            )
        base = PortalComposerProfile.objects.filter(is_active=True).first()
        host = base.domain_or_ip if base else "127.0.0.1:8080"
        prof = PortalComposerProfile.objects.create(
            customer_name=txt[:120],
            domain_or_ip=host,
            bot_username=tag,
        )
        return (
            f"\u2705 \u041e\u0431\u044a\u0435\u043a\u0442 \u0441\u043e\u0437\u0434\u0430\u043d: <b>{prof.customer_name}</b>!\n"
            f"\U0001f449 \u041e\u0442\u043a\u0440\u044b\u0442\u044c \u0432\u0430\u0448 \u0438\u043c\u0435\u043d\u043d\u043e\u0439 \u043a\u0430\u0431\u0438\u043d\u0435\u0442 \u0438 \u0441\u043c\u0435\u0442\u0443: http://{prof.domain_or_ip}/client/{prof.id}/"
        )
    return f"\U0001f3e0 \u0412\u0430\u0448 \u043e\u0431\u044a\u0435\u043a\u0442: <b>{prof.customer_name}</b>\n\U0001f449 \u041a\u0430\u0431\u0438\u043d\u0435\u0442: http://{prof.domain_or_ip}/client/{prof.id}/"
