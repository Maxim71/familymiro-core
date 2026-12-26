from pathlib import Path
import re
from django.core.files.storage import default_storage
from django.core.files.base import ContentFile
from storage_control.models import PortalComposerProfile, PurchaseRequest, KeyChangeAuditLog
from storage_control.services.turtle_geometry_auditor import audit_building_geometry
from storage_control.services.finishing_estimator_yozhik import build_house_finishing_kp
from storage_control.services.dag_montecarlo_engine import run_yozhik_dag_montecarlo
from storage_control.services.yozhik_human_explainer import explain_for_customer
from storage_control.services.blueprint_understanding import build_understanding_packet

RASTER_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}


def _ocr_pil_image(img) -> tuple[str, float]:
    try:
        import pytesseract
        for lang in ("rus+eng", "eng"):
            try:
                data = pytesseract.image_to_data(img, lang=lang, output_type=pytesseract.Output.DICT)
                words, confs = [], []
                for txt, conf in zip(data.get("text", []), data.get("conf", [])):
                    t = (txt or "").strip()
                    if t:
                        words.append(t)
                        try:
                            c = float(conf)
                            if c >= 0:
                                confs.append(c)
                        except (TypeError, ValueError):
                            pass
                avg_prob = round(sum(confs) / len(confs) / 100.0, 2) if confs else 0.55
                return " ".join(words), avg_prob
            except Exception:
                continue
    except Exception:
        pass
    return "", 0.0


def _extract_lines_from_uploaded_file(uploaded_file) -> tuple[str, list[str], dict]:
    meta = {"mode": "none", "ocr_prob": 0.0, "scale": "1:100", "scale_prob": 0.45, "pages": 0}
    if not uploaded_file:
        return "", [], meta

    saved_rel = default_storage.save(f"intake/{uploaded_file.name}", ContentFile(uploaded_file.read()))
    abs_path = Path(default_storage.path(saved_rel))
    ext = abs_path.suffix.lower()
    lines: list[str] = []
    probs: list[float] = []

    if ext == ".pdf":
        from storage_control.services.auto_pdf_page_scaler import auto_read_pdf_adaptive
        auto_lines, auto_meta = auto_read_pdf_adaptive(abs_path, ocr_fn=None)
        lines.extend(auto_lines)
        meta["pages"] = auto_meta["total_pages"]
        meta["mode"] = auto_meta["strategy"]
        meta["ocr_prob"] = 0.92 if auto_lines else 0.55
    elif False:
        try:
            from pypdf import PdfReader
            reader = PdfReader(str(abs_path))
            meta["pages"] = len(reader.pages)
            for page in reader.pages[:12]:
                txt = page.extract_text() or ""
                lines.extend(ln.strip() for ln in txt.splitlines() if ln.strip())
            if lines:
                meta["mode"] = "pdf_text"
                meta["ocr_prob"] = 0.94
        except Exception:
            pass

        if len(" ".join(lines)) < 40:
            meta["mode"] = "pdf_raster_ocr"
            try:
                import pypdfium2 as pdfium
                pdf = pdfium.PdfDocument(str(abs_path))
                meta["pages"] = len(pdf)
                for idx in range(min(len(pdf), 6)):
                    bitmap = pdf[idx].render(scale=2.0)
                    pil_img = bitmap.to_pil()
                    ocr_txt, prob = _ocr_pil_image(pil_img)
                    if ocr_txt:
                        lines.extend(ln.strip() for ln in re.split(r"[\r\n]+|(?<=[.;])\s{2,}", ocr_txt) if ln.strip())
                        probs.append(prob)
            except Exception:
                pass
            if probs:
                meta["ocr_prob"] = round(sum(probs) / len(probs), 2)
    elif ext in RASTER_EXTS:
        meta["mode"] = "image_ocr"
        meta["pages"] = 1
        try:
            from PIL import Image
            with Image.open(str(abs_path)) as pil_img:
                ocr_txt, prob = _ocr_pil_image(pil_img.convert("RGB"))
                if ocr_txt:
                    lines.extend(ln.strip() for ln in re.split(r"[\r\n]+|(?<=[.;])\s{2,}", ocr_txt) if ln.strip())
                meta["ocr_prob"] = prob
        except Exception:
            pass
    elif ext in (".dwg", ".dxf"):
        from storage_control.site_issue_resolver import inspect_cad_or_volume_file
        meta["mode"] = f"cad_{ext.lstrip('.')}"
        meta["pages"] = 1
        lines = inspect_cad_or_volume_file(abs_path)
        meta["ocr_prob"] = 0.88 if lines else 0.55
    elif ext in (".txt", ".csv"):
        meta["mode"] = "plain_text"
        meta["pages"] = 1
        meta["ocr_prob"] = 0.96
        lines = [ln.strip() for ln in abs_path.read_text(encoding="utf-8", errors="ignore").splitlines() if ln.strip()]

    blob = " ".join(lines)
    m_scale = re.search(r"\b(?:М|M|масштаб)?\s*1\s*[:/]\s*(20|25|50|75|100|150|200|500)\b", blob, re.I)
    if m_scale:
        meta["scale"] = f"1:{m_scale.group(1)}"
        meta["scale_prob"] = round(min(0.98, max(0.72, meta["ocr_prob"] or 0.82)), 2)
    elif lines:
        meta["scale_prob"] = round(min(0.70, max(0.50, meta["ocr_prob"] or 0.55)), 2)

    return str(abs_path), lines, meta


def _detect_yozhik_intent(blob: str) -> dict:
    low = (blob or "").lower()
    themes = []
    if any(k in low for k in ("ei60", "ei30", "дпс", "противопожар", "мчс", "57327")):
        themes.append("противопожарные преграды и двери (EI60)")
    if any(k in low for k in ("сануз", "душ", "гидроизол", "керамогран", "плитк")):
        themes.append("мокрые зоны и облицовка")
    if any(k in low for k in ("штукатур", "шпакл", "обои", "покраск", "перегород")):
        themes.append("стены, перегородки и чистовая отделка")
    if any(k in low for k in ("тц", "офис", "коммерч", "магазин", "склад", "гасн")):
        themes.append("коммерческий объект / контроль ГАСН")
    if not themes:
        themes.append("комплексная отделка по ведомости")
    return {"themes": themes, "primary": themes[0]}


def process_external_client_intake(
    client_name: str,
    user_note: str,
    claimed_floor: float = 90.0,
    claimed_walls: float = 270.0,
    height: float = 2.85,
    file_name: str = "",
    uploaded_file=None,
) -> dict:
    clean_name = (client_name or "").strip()[:80] or "Частный заказчик"
    saved_path, file_lines, ocr_meta = _extract_lines_from_uploaded_file(uploaded_file)
    if uploaded_file and not file_name:
        file_name = uploaded_file.name

    combined_lines = list(file_lines) + [ln.strip() for ln in (user_note or "").splitlines() if ln.strip()]
    intent = _detect_yozhik_intent(" ".join(combined_lines) + " " + clean_name)
    pkt = build_understanding_packet(
        raw_lines=combined_lines,
        source_name=file_name or clean_name,
        scale=ocr_meta["scale"],
        claimed_floor=claimed_floor,
        claimed_walls=claimed_walls,
        height=height,
    )

    m_w = re.search(r"(\d{2,3})\s*(?:кв|м2|м²)", user_note or "", re.I)
    if m_w and claimed_walls == 270.0:
        claimed_walls = float(m_w.group(1))

    geo = audit_building_geometry(claimed_floor_m2=claimed_floor, claimed_walls_m2=claimed_walls, ceiling_height_m=height)
    exact_floor = geo["turtle_exact"]["floor_m2"]
    exact_walls = geo["turtle_exact"]["walls_net_m2"]

    title = f"{clean_name} — Объект ({exact_floor:.0f} м² / {exact_walls:.0f} м² стен · M {ocr_meta['scale']})"
    prof = PortalComposerProfile.objects.create(customer_name=title[:120], domain_or_ip="127.0.0.1:8080", bot_username="@external_web")

    DocM = PurchaseRequest._meta.get_field("document").related_model
    doc = DocM.objects.order_by("-id").first()
    if doc:
        if pkt.elements:
            for el in pkt.elements[:25]:
                PurchaseRequest.objects.create(
                    document=doc,
                    material_name=f"[#{prof.id} {clean_name[:20]}] {el.mark} {el.name}"[:180],
                    required_qty=float(el.qty),
                    unit=el.unit,
                )
        else:
            kp_tmp = build_house_finishing_kp(area_m2=exact_floor, client_name=title, save_to_db=False)
            for r in kp_tmp["rows"]:
                PurchaseRequest.objects.create(
                    document=doc,
                    material_name=f"[#{prof.id} {clean_name[:20]}] {r['zone']}: {r['material']}"[:180],
                    required_qty=float(r["qty"]),
                    unit=r["unit"],
                )

        import asyncio
    from storage_control.services.zhuk_turtle_triton_bus import run_always_on_engine
    bus = asyncio.run(run_always_on_engine(prof.id, clean_name, file_lines, user_note, ocr_meta["scale"]))
    if bus["zhuk"]["is_kzh"]:
        kzh_title = f"{clean_name} — КЖ ({bus['triton']['concrete_order_m3']} м³ {bus['zhuk']['concrete_grade']} / {bus['triton']['rebar_order_kg']} кг арматуры · M {ocr_meta['scale']})"
        prof.customer_name = kzh_title[:120]
        prof.save(update_fields=["customer_name"])
        title = prof.customer_name
        if doc:
            PurchaseRequest.objects.filter(document=doc, material_name__startswith=f"[#{prof.id} ").delete()
            for r in bus["triton"]["rows"]:
                PurchaseRequest.objects.create(
                    document=doc,
                    material_name=f"[#{prof.id} {clean_name[:20]}] {r['zone']}: {r['material']}"[:180],
                    required_qty=float(r["qty"]),
                    unit=r["unit"],
                )
        from storage_control.services.sheet_universal_multiplier import (
        enrich_sheet_with_db_logic,
        extract_everything_from_sheet,
    )
    sheet_items = extract_everything_from_sheet(file_lines, user_note=user_note, limit=60)
    multiplied = enrich_sheet_with_db_logic(sheet_items, exclude_client_id=prof.id)
    if doc and multiplied:
        PurchaseRequest.objects.filter(document=doc, material_name__startswith=f'[#{prof.id} ').delete()
        for row in multiplied:
            PurchaseRequest.objects.create(
                document=doc,
                material_name=f'[#{prof.id} {clean_name[:18]}] [ЛИСТ] {row["sheet"]}'[:180],
                required_qty=1.0,
                unit='лист',
            )
            PurchaseRequest.objects.create(
                document=doc,
                material_name=f'[#{prof.id} {clean_name[:18]}] [+ЛОГИКА] {row["logic"]}'[:180],
                required_qty=1.0,
                unit='расч.',
            )
    kp = build_house_finishing_kp(area_m2=exact_floor, client_name=title, save_to_db=False)
    sim = run_yozhik_dag_montecarlo(brigade="BRIGADE-01", area_m2=exact_floor, deadline_days=max(28.0, round(exact_floor * 0.34, 1)), n_sims=1000)
    expl = explain_for_customer(client_name=clean_name, claimed_floor=claimed_floor, claimed_walls=claimed_walls, height=height)

    KeyChangeAuditLog.objects.create(
        action="EXTERNAL_CLIENT_9_WAGONS_DONE",
        canonical_key=f"CLIENT-{prof.id}",
        old_alias=f"MODE:{ocr_meta['mode']} SCALE:{ocr_meta['scale']}({int(ocr_meta['scale_prob']*100)}%) PARSED:{len(pkt.elements)}",
        new_alias=f"INTENT:{intent['primary'][:38]} | TOTAL:{kp['total_rub']:.0f}",
        scope="public_intake",
    )
    from storage_control.services.yozhik_cascade_bus import notify_manager_from_zhuk
    notify_manager_from_zhuk(prof.id, clean_name, file_name or "")
    if saved_abs_path and str(saved_abs_path).lower().endswith('.pdf'):
        from storage_control.services.ops_queue_and_edo import enqueue_ocr_job
        enqueue_ocr_job(prof.id, str(saved_abs_path))
    from storage_control.services.fleet_standby_dispatcher import launch_all_wagons_sequentially
    launch_all_wagons_sequentially(prof.id, title)
    return {
        "profile_id": prof.id,
        "title": title,
        "geo": geo,
        "kp": kp,
        "sim": sim,
        "explain": expl,
        "parsed_count": len(pkt.elements),
        "ocr_meta": ocr_meta,
        "yozhik_intent": intent,
    }
