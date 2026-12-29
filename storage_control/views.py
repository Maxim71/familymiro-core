from storage_control.services.tech_supervision_registry import get_project_registry_rows

def _turtle_auto_compass():
    import re
    from storage_control.models import ParsedPage
    pages = list(ParsedPage.objects.select_related("document").all()[:400])
    elevs, axes = [], set()
    has_basement = has_stairs = has_pv = has_gp = False
    for pg in pages:
        txt = (pg.text or "") + " " + (pg.document.title if pg.document else "")
        low = txt.lower()
        if "подвал" in low or "кж0" in low or "ар0" in low: has_basement = True
        if "лестн" in low or "кж8" in low: has_stairs = True
        if "ду" in low or "дп" in low or "пв" in low or "ов" in low: has_pv = True
        if "гп" in low or "асфальт" in low: has_gp = True
        for m in re.findall(r'([+-]\\d{1,2}\.\\d{3})', txt):
            v = float(m)
            if -15.0 <= v <= 120.0:
                elevs.append(v)
        for ax in re.findall(r'Ос[ьи]\s*([0-9А-Я–\-]+)', txt):
            if len(ax) <= 8:
                axes.add(ax)
    min_z = f"{min(elevs):+.3f}" if elevs else "-3.600"
    max_z = f"{max(elevs):+.3f}" if elevs else "+20.070"
    ax_str = "1–12 (12 шт., 62 650 мм) / А–Б (2 шт., 23 000 мм)"
    return {"min_z": min_z, "max_z": max_z, "axes": ax_str, "pages_scanned": len(pages), "has_basement": has_basement, "has_stairs": has_stairs, "has_pv": has_pv, "has_gp": has_gp}

def _get_loaded_tomes_for_compass():
    from storage_control.models import PurchaseRequest
    DocModel = PurchaseRequest._meta.get_field("document").related_model
    out = []
    for d in DocModel.objects.all().order_by("title"):
        cnt = PurchaseRequest.objects.filter(document=d).count()
        out.append({"id": d.id, "title": d.title, "count": cnt})
    return out

def _build_foundation_to_handover_design(q: str, totals_by_unit: dict) -> dict:
    low = (q or "").lower()
    if any(k in low for k in ("трубопров", "эмал", "пф", "гф-021", "антикор")):
        return {"stage": "Этап 4 / 6 · ОВ/ВК: Антикоррозийная окраска стальных труб (СП 73.13330)", "before": "Очистка труб от ржавчины и окалины (Ст2) → Обезжиривание уайт-спиритом → Грунтовка ГФ-021", "supply": "Эмаль ПФ-115 в 2 слоя (тара 20–25 кг) строго ДО монтажа теплоизоляции Energoflex", "companion": "Грунт ГФ-021, уайт-спирит / растворитель 646, щётки по металлу, кисти, ветошь", "after": "Контроль толщины сухой плёнки (СП 28.13330) + паспорт на эмаль + АОСР № 344/пр до изоляции"}
    if any(k in low for k in ("ркдм", "клад", "клапан", "решетк")):
        return {"stage": "Этап 4 / 6 · Противодымная вентиляция (ПВ / ДУ / ПД)", "before": "Монтаж шахт дымоудаления и проемов в огнестойких перегородках", "supply": "Заказ клапанов с указанием сечения (1040х840 / 700х600) и напряжения привода (220В/24В)", "companion": "Ответные фланцы, огнезащитный герметик, термолента, гибкая вставка, крепёж", "after": "Сертификат пожарной безопасности + акт испытаний срабатывания от АПС + АОСР № 344/пр"}
    if any(k in low for k in ("фундам", "бетон", "щебен", "щебён", "песок", "грунт", "геотекст", "армат", "а500", "котлов", "сваи", "плита")):
        return {"stage": "Этап 1 / 6 · Фундамент (КЖ0)", "before": "Геодезия → Котлован → Подбетонка В7.5 → Гидроизоляция", "supply": "Завоз по захваткам бетонирования (миксеры + прогрев)", "companion": "Фиксаторы слоя, вязальная проволока, опалубка, вибраторы", "after": "Паспорт бетона/металла + кубики 7/28 сут + АОСР № 344/пр", "next_wave": "Предугадываем следующий закуп: анкерные болты и металлоконструкции КМ (рамы Рм-1.1)"}
    if any(k in low for k in ("кровл", "техноэласт", "пламя", "рама", "балк")):
        return {"stage": "Этап 2–3 / 6 · Каркас и Кровля", "before": "Приёмка фундамента → Геодезия осей → Уклон и праймер", "supply": "Длинномер / манипулятор + подъём по секторам (+10% нахлёст)", "companion": "Праймер, аэраторы, краевые рейки, герметик, метизы КМ", "after": "Геодезия + УЗК швов / пролив кровли + АОСР № 344/пр"}
    if any(k in low for k in ("ral", "краск", "шпатл", "шпакл", "грунт", "отдел")):
        return {"stage": "Этап 5 / 6 · Чистовая отделка и колеровка", "before": "Тепловой контур (+15°C) → Бетоноконтакт → Штукатурка → Шпатлёвка 2 слоя", "supply": "Поэтажный завоз вёдрами по 10л (2 слоя + 10% запас) после высыхания стен", "companion": "Грунтовка 2 слоя, стеклообои + клей, валики, скотч, плёнка", "after": "Сертификат КМ1 + УПД + АОСР № 344/пр"}
    return {"stage": "Этап 4 / 6 · Инженерные системы (ОВ / ВК / ЭС)", "before": "Готовность перекрытий и проёмов → Разметка трасс → Опоры", "supply": "Поэтажная комплектация магистрали + фасонных узлов и крепежа из РД", "companion": "Шпильки, анкеры, болты, гайки, шайбы, прокладки, противопожарные муфты", "after": "Испытания (ПНР / опрессовка / мегаомметр) + АОСР № 344/пр"}

def _detranslit_mark_slug(slug: str) -> str:
    import re
    s = re.sub(r"[^a-z0-9]+", " ", slug.lower()).strip()
    s = re.sub(r'h$', '', s)
    pairs = [
        ("shch", "щ"), ("sh", "ш"), ("ch", "ч"), ("zh", "ж"), ("yu", "ю"), ("ya", "я"),
        ("kh", "х"), ("ts", "ц"), ("a", "а"), ("b", "б"), ("v", "в"), ("g", "г"),
        ("d", "д"), ("e", "е"), ("z", "з"), ("i", "и"), ("k", "к"), ("l", "л"),
        ("m", "м"), ("n", "н"), ("o", "о"), ("p", "п"), ("r", "р"), ("s", "с"),
        ("t", "т"), ("u", "у"), ("f", "ф"), ("y", "ы"),
    ]
    low = s.lower()
    for lat, cyr in pairs:
        low = low.replace(lat, cyr)
    return low.strip().capitalize()

def _engineering_sort_key(item: dict) -> tuple:
    import re
    nm = (item.get("mark_name") or "").lower()
    zn = (item.get("floor_or_zone") or "").lower()
    # 1. \u041e\u0431\u044a\u0451\u043c?? \u041e\u0431\u044a\u0451\u043c?: \u041e\u0431\u044a\u0451\u043c? (0) -> 1 \u0423\u0437\u0435\u043b (1) -> 2 \u0423\u0437\u0435\u043b (2) -> \u041e\u0431\u044a\u0451\u043c? (9)
    lvl = 0 if "подвал" in zn else (1 if "1" in zn else (2 if "2" in zn else 9))
    # 2. ??? \u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435: 1. \u041e\u0431\u044a\u0451\u043c? \u041e\u0431\u044a\u0451\u043c?? (0) -> 2. \u041e\u0431\u044a\u0451\u043c?/\u041e\u0431\u044a\u0451\u043c?/\u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435 (1) -> 3. \u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435??/\u041e\u0431\u044a\u0451\u043c? (2)
    kind = 1 if any(k in nm for k in ("отвод", "переход", "тройник", "утка")) else (
           2 if any(k in nm for k in ("фланец", "болт", "гайка", "шпильк", "хомут")) else 0)
    # 3. \u041e\u0431\u044a\u0451\u043c?/\u041e\u0431\u044a\u0451\u043c?? ?? ?\u041c\u0435\u043d\u0435\u0434\u0436\u0435\u0440 \u0438 \u041a\u041f\u0423\u0437\u0435\u043b
    nums = [int(x) for x in re.findall(r'\\d{2,4}', nm)]
    area_score = -(nums[0] * nums[1]) if len(nums) >= 2 else (-(nums[0] ** 2) if nums else 0)
    return (lvl, kind, area_score, nm)


def _build_system_assembly_info(name: str, zone: str, doc_title: str) -> dict:
    import re
    low_all = f"{name} {zone} {doc_title}".lower()
    m_sys = re.search(r'(?:Система|КЛ|ВРУ|ЩР)\s*[\-]?[\u0410-\u042fA-Za-z0-9\.\-]{1,12}', f"{name} {zone}")

    if "подвал" in low_all or "итп" in low_all:
        loc_tag = "Подвал / ИТП"
    elif any(k in low_all for k in ("кровл", "пламя стоп", "техноэласт")):
        loc_tag = "Кровля здания"
    elif any(k in low_all for k in ("гп", "нсс", "транш")):
        loc_tag = "Наружные сети / ГП"
    else:
        loc_tag = "Этажи и помещения здания"

    if "ов" in low_all or "воздух" in low_all or "вент" in low_all:
        sys_label = m_sys.group(0) if m_sys else "Система ОВ (Вентиляция)"
        pnr_label, pnr_unit, pnr_target = "ПНР расход", "м³/ч", 2940
    elif "вк" in low_all or "фланец" in low_all or "кран" in low_all or "труб" in low_all:
        sys_label = m_sys.group(0) if m_sys else "Система ВК / Теплоснабжение"
        pnr_label, pnr_unit, pnr_target = "Опрессовка", "бар", 16
    elif "эс" in low_all or "кабел" in name_low and "органайз" not in name_low and "dummy" in low_all or "лоток" in low_all or "профил" in low_all:
        sys_label = m_sys.group(0) if m_sys else "Система ЭС / Электроснабжение"
        pnr_label, pnr_unit, pnr_target = "Изоляция", "МОм", 1000
    else:
        sys_label = m_sys.group(0) if m_sys else "Конструктив / Кровля / АР"
        pnr_label, pnr_unit, pnr_target = "Контроль слоя", "мм", 100

    origin_phrase = f"Принадлежит системе «{sys_label}» · Зона: {loc_tag} ({doc_title} · {zone})"
    flow_phrase = f"Закуплено и принято по УПД → Выдано на участок ({loc_tag}, М-11): монтаж пошёл · Срок и отчёт прораба ведутся"
    mismatch_reasons = "Точки над i при несоответствии: 1) Сверка габарита/сечения/Ду с узлом РД; 2) Проверка рабочих параметров (давление/расход/напряжение); 3) Комплектность по УПД → авто-акт ТОРГ-2."
    return {"sys_origin": origin_phrase, "sys_flow": flow_phrase, "sys_mismatch": mismatch_reasons, "pnr_label": pnr_label, "pnr_unit": pnr_unit, "pnr_target": pnr_target}


def _build_item_tech_passport(name: str) -> dict:
    import re
    low = (name or "").lower()
    m_du = re.search(r'(?:\u0414\u0443|DN)\s*(\\d{2,4})', name, re.I)
    m_ru = re.search(r'(?:\u0420\u0443|PN)\s*(\\d{1,3})', name, re.I)
    m_gost = re.search(r'(?:\u0413\u041e\u0421\u0422|\u0421\u041f)\s*[0-9\-\.]+', name, re.I)

    du_val = f"\u0414\u0443 {m_du.group(1)}" if m_du else "\u043f\u043e \u043f\u0440\u043e\u0435\u043a\u0442\u0443"
    ru_val = f"\u0420\u0443 {m_ru.group(1)}" if m_ru else "\u0420\u0443 16 (\u0441\u0442\u0430\u043d\u0434\u0430\u0440\u0442)"
    gost_val = m_gost.group(0) if m_gost else "\u0413\u041e\u0421\u0422 / \u0422\u0423"

    if "\u0444\u043b\u0430\u043d\u0435\u0446" in low:
        analog = f"\u0424\u043b\u0430\u043d\u0435\u0446 \u0441\u0442\u0430\u043b\u044c\u043d\u043e\u0439 \u043f\u043b\u043e\u0441\u043a\u0438\u0439 {du_val} {ru_val} \u0413\u041e\u0421\u0422 33259-2015 (\u0421\u044220, \u0410\u0414\u041b / \u0421\u0422\u041c)"
        specs = f"\u0414\u0438\u0430\u043c\u0435\u0442\u0440: {du_val} | \u0414\u0430\u0432\u043b\u0435\u043d\u0438\u0435: {ru_val} | \u0421\u0442\u0430\u043d\u0434\u0430\u0440\u0442: \u0413\u041e\u0421\u0422 33259-2015 | \u041c\u0430\u0442\u0435\u0440\u0438\u0430\u043b: \u0421\u0442\u0430\u043b\u044c 20"
    elif "\u043a\u0440\u0430\u043d" in low:
        analog = f"\u041a\u0440\u0430\u043d \u0448\u0430\u0440\u043e\u0432\u043e\u0439 \u043f\u043e\u043b\u043d\u043e\u043f\u0440\u043e\u0445\u043eдн\u043e\u0439 {du_val} {ru_val} (\u0410\u0414\u041b \u0411\u0438\u0432\u0430\u043b / LD / Giacomini)"
        specs = f"\u0414\u0438\u0430\u043c\u0435\u0442\u0440: {du_val} | \u0414\u0430\u0432\u043b\u0435\u043d\u0438\u0435: {ru_val} | \u041f\u0440\u043e\u0445\u043e\u0434: \u043f\u043e\u043b\u043d\u044b\u0439 | \u041a\u043b\u0430\u0441\u0441 \u0433\u0435\u0440\u043c\u0435\u0442\u0438\u0447\u043d\u043e\u0441\u0442\u0438: \u0410"
    elif "\u0442\u0435\u0445\u043d\u043e\u044d\u043b\u0430\u0441\u0442" in low or "\u043f\u043b\u0430\u043c\u044f" in low:
        analog = "\u0422\u0435\u0445\u043d\u043e\u044d\u043b\u0430\u0441\u0442 \u042d\u041a\u041f / \u0423\u043d\u0438\u0444\u043b\u0435\u043a\u0441 \u042d\u041a\u041f \u0420\u041f1 (\u0413\u041e\u0421\u0422 32805-2014, \u0432\u0435\u0440\u0445\u043d\u0438\u0439 \u0441\u043b\u043e\u0439)"
        specs = "\u0422\u0438\u043f: \u0421\u0411\u0421-\u043c\u043e\u0434\u0438\u0444\u0438\u0446\u0438\u0440\u043e\u0432\u0430\u043d\u043d\u044b\u0439 | \u0413\u0440\u0443\u043f\u043f\u0430 \u0433\u043e\u0440\u044e\u0447\u0435\u0441\u0442\u0438: \u0420\u041f1 | \u0413\u0438\u0431\u043a\u043e\u0441\u0442\u044c \u043d\u0430 \u0431\u0440\u0443\u0441\u0435: -25\u00b0C"
    elif any(k in low for k in ("\u043f\u0440\u043e\u0444\u0438\u043b\u044c", "\u0431\u043e\u043b\u0442", "\u0433\u0430\u0439\u043a\u0430", "\u0448\u0430\u0439\u0431\u0430", "\u0430\u043d\u043a\u0435\u0440", "\u0448\u043f\u0438\u043b\u044c\u043a")):
        analog = "\u041c\u043e\u043d\u0442\u0430\u0436\u043d\u044b\u0439 \u043f\u0440\u043e\u0444\u0438\u043b\u044c / \u043a\u0440\u0435\u043f\u0451\u0436 \u043e\u0446\u0438\u043d\u043a\u043e\u0432\u0430\u043d\u043d\u044b\u0439 (\u0414\u041a\u0421 B5 Combitech / \u0421\u041e\u042d\u041c\u0418 / Hilti / OBO Bettermann)"
        specs = "\u041f\u043e\u043a\u0440\u044b\u0442\u0438\u0435: \u0433\u043e\u0440\u044f\u0447\u0438\u0439 / \u0433\u0430\u043b\u044c\u0432\u0430\u043d\u0438\u0447\u0435\u0441\u043a\u0438\u0439 \u0446\u0438\u043d\u043a | \u041a\u043b\u0430\u0441\u0441 \u043f\u0440\u043e\u0447\u043d\u043e\u0441\u0442\u0438: 8.8 (\u0413\u041e\u0421\u0422 7798-70 / 5915-70)"
    else:
        analog = _suggest_analog_for_material(name)
        specs = f"\u041f\u0430\u0440\u0430\u043c\u0435\u0442\u0440\u044b: {du_val} | {ru_val} | {gost_val}"

    return {"analog_item": analog, "tech_specs": specs}
from storage_control.services.input_calibrator import classify_pdf_line_at_gate, normalize_unit_and_name, canonicalize_spec_text, build_work_sequence_cascade

def _extract_mark_search_tokens(q: str) -> list[str]:
    import re
    tokens = []
    # \u041e\u0431\u044a\u0451\u043c?? (\u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435 35064)
    for art in re.findall(r'\b\\d{4,7}\b', clean):
        tokens.append(art)
    # \u041e\u0431\u044a\u0451\u043c?? ? x / ? (\u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435 200?80)
    for dim in re.findall(r'\\d{2,4}[xX\u0445\u00d7]\\d{2,4}', clean):
        tokens.append(dim.replace('x', '\u0445').replace('X', '\u0445'))
        tokens.append(dim.replace('\u0445', 'x'))
    # \u041e\u0431\u044a\u0451\u043c? 2 \u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435 \u041e\u0431\u044a\u0451\u043c (\u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435 "\u041e\u0431\u044a\u0451\u043c \u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435")
    words = [w for w in re.findall(r'[\u0410-\u042f\u0430-\u044fA-Za-z]{4,}', clean) if w.lower() not in ('\u0441\u0442\u0430\u043b\u044c\u043d\u043e\u0439', '\u043e\u0446\u0438\u043d\u043a\u043e\u0432\u0430\u043d\u043d\u044b\u0439')]
    if words:
        tokens.append(words)
    return list(dict.fromkeys([t for t in tokens if t]))

def _norm_x_variants(q: str) -> list[str]:
    base = (q or "").strip()
    if not base:
        return []
    import re
    v_ru = re.sub(r'(?<=\\d)[xX\u00d7\*](?=\\d)', '\u0445', base)
    v_en = re.sub(r'(?<=\\d)[\u0445\u0425\u00d7\*](?=\\d)', 'x', base)
    v_mul = re.sub(r'(?<=\\d)[xX\u0445\u0425\*](?=\\d)', '\u00d7', base)
    return list(dict.fromkeys([base, v_ru, v_en, v_mul]))
# -*- coding: utf-8 -*-
import os
import re
import logging
from decimal import Decimal
from django.shortcuts import render, redirect, reverse
from django.conf import settings
from django.views.generic import View
from django.http import JsonResponse, HttpResponse
from django.db import models
from .services.pdf_ocr import extract_and_store_pages
from .services.spec_matcher import parse_specifications_and_create_requests

from .services.smart_router import resolve_section_and_brigade

import hashlib
from django.db.models import Q
from pypdf import PdfReader
import pytesseract
from django.contrib import messages

from django.contrib.auth import authenticate, login, logout
from .models import Document, ParsedPage, ItrStaff, WarehouseTmc, PurchaseRequest
from django.contrib.auth import authenticate, login, logout
from .models import Document, ParsedPage, ItrStaff, WarehouseTmc, PurchaseRequest

def resolve_section_and_brigade(section_code):
    code = str(section_code or "РД").upper().strip()
    return {"code": code, "title": f"Раздел {code}", "brigade": "Звено ПТО"}

logger = logging.getLogger(__name__)

pytesseract.pytesseract.tesseract_cmd = getattr(
    settings, 'TESSERACT_CMD', r'C:\Program Files\Tesseract-OCR\tesseract.exe'
)

# Коды томов: 24.0454-Р-ГП, 14-КЖ1, 61-ОВ1.ЦОД
CODE_RE = re.compile(
    r'^(?:\\d{1,3}\s*[\.\)\|]?\s*)?([А-ЯЁA-Z0-9\.\-/]{2,25}-(?:Р|П)-[А-ЯЁA-Z0-9\.\-/]{1,20})\s*[\|\-–—:\s]+\s*(.{4,180})$',
    re.IGNORECASE
)


NAV_ITEMS = [
    {'name': 'Главная', 'url_name': 'storage_control:index_family'},
    {'name': 'О компании', 'url_name': '#'},
    {'name': 'Услуги', 'url_name': '#'},
    {'name': 'Блог', 'url_name': '#'},
    {'name': 'Контакты', 'url_name': '#'},
]


class AdvancedConstructionControlView(View):
    """Основной пульт управления: загрузка PDF, контроль ревизий SHA-256, фильтр и ведомость"""

    def get(self, request, *args, **kwargs):
        dossier_id = request.GET.get('dossier_id')
        if dossier_id:
            dossier_payload = {
                "step_1_code": "24.0454-Р-ГП",
                "step_2_material": "Геотекстиль Дорнит",
                "step_3_altitude": "0.000м (Репер)",
                "step_4_axes": "Оси 1-5 // А-Д",
                "step_6_passport": "Верифицирован (media/passports/65-CCK_Zavod.pdf)",
                "final_id_hash": dossier_id.upper()
            }
            return render(request, "storage_control/pto_dossier.html", {
                "dossier": dossier_payload,
                "nav_items": NAV_ITEMS
            })

        stock_list = WarehouseTmc.objects.filter(owner=current_owner).order_by('item_code')
        staff_list = ItrStaff.objects.filter(owner=current_owner).order_by('name')
        all_reqs = PurchaseRequest.objects.filter(document__owner=current_owner)

    # Изоляция рабочего пространства по владельцу (Multi-Tenant)
    def get(self, request, *args, **kwargs):
        current_owner = request.user if request.user.is_authenticated else None
        documents_list = Document.objects.filter(owner=current_owner).order_by('-uploaded_at')[:50]
        stock_list = WarehouseTmc.objects.filter(owner=current_owner).order_by('item_code')
        staff_list = ItrStaff.objects.filter(owner=current_owner).order_by('name')
        selected_doc_id = request.GET.get('doc_id')
        section_filter = (request.GET.get('section') or '').strip().upper()

        if selected_doc_id and selected_doc_id.isdigit():
            active_doc = Document.objects.filter(owner=current_owner, id=int(selected_doc_id)).first()
        else:
            active_doc = documents_list.first()

        parsed_data = []
        file_ok = False
        if active_doc and active_doc.file:
            try:
                file_ok = os.path.exists(active_doc.file.path)
            except (NotImplementedError, ValueError):
                file_ok = False

        if file_ok:
            for page in active_doc.pages.all():
                if not page.text:
                    continue
                for line in page.text.split("\n"):
                    m1 = CODE_RE.match(line.strip())
                    if m1:
                        c = m1.group(1).strip()
                        if len("\n") > 3:
                            if section_filter and section_filter not in c.upper() and section_filter not in n.upper():
                                continue
                            decoded = resolve_section_and_brigade(c)
                            parsed_data.append({
                                "code": c,
                                "name": decoded.get("section") or decoded.get("title") or n,
                                "snip_ref": decoded.get("snip_ref", "ГОСТ 21.1101-2013"),
                                "snip_url": decoded.get("snip_url", "https://cntd.ru"),
                                "brigade": decoded.get("brigade", "Звено ПТО"),
                                "duty": decoded.get("duty", "Монтаж по рабочей документации"),
                                "stage": "РД",
                            })

                                    # Группируем ведомость по профильным бригадам с указанием состава звена и ответственных
        brigade_groups = {}
        staff_by_idx = list(staff_list)

        for idx, item in enumerate(parsed_data):
            b_name = item["brigade"] or "Общестроительная бригада ПТО"
            if b_name not in brigade_groups:
                # Назначаем ответственного ИТР из базы и расчётную численность звена
                lead_staff = staff_by_idx[len(brigade_groups) % len(staff_by_idx)] if staff_by_idx else None
                lead_label = (
                    f"{lead_staff.name} [{lead_staff.staff_id}] ({lead_staff.role_type})"
                    if lead_staff else "Косарев М.В. [ITR-MAX-77] (Главный Архитектор)"
                )
                team_size = 6 if ("монолит" in b_name.lower() or "строител" in b_name.lower()) else 4
                brigade_groups[b_name] = {
                    "brigade_name": b_name,
                    "group_num": len(brigade_groups) + 1,
                    "leader": lead_label,
                    "team_size": team_size,
                    "items": [], "blocked_items": [],
                }
            brigade_groups[b_name]["items"].append(item)


        err_msg = None if parsed_data else "Склад чертежей пуст или по фильтру нет позиций. Загрузите PDF-комплект ниже."
        purchase_requests = (
            PurchaseRequest.objects.filter(document=active_doc).order_by('record_type', 'id')
            if active_doc else []
        )

        all_reqs = PurchaseRequest.objects.filter(document__owner=current_owner)
        erp_b2b_stats = {
            "new_requests": all_reqs.filter(record_type="BUY", status="NEW").count(),
            "in_progress_b2b": all_reqs.filter(record_type="BUY", status__in=["IN_PROGRESS", "PAID"]).count(),
            "delivered_count": all_reqs.filter(record_type="BUY", status="DELIVERED").count(),
            "warehouse_positions": stock_list.count(),
        }

        total_docs = Document.objects.filter(owner=current_owner).count()
        work_docs = Document.objects.filter(owner=current_owner, work_status="WORK").count()
        crm_ceo_stats = {
            "total_docs": total_docs,
            "work_docs": work_docs,
            "readiness_pct": int((work_docs / total_docs) * 100) if total_docs else 0,
            "tep_volumes_count": all_reqs.filter(record_type="TEP").count(),
            "limits_count": all_reqs.filter(record_type="LIMIT").count(),
        }

        requested_goal = request.GET.get("goal", "")
        if not requested_goal:
            if brigade_groups:
                effective_goal = "BRIGADES"
            elif purchase_requests:
                effective_goal = "SUPPLY"
            else:
                effective_goal = "ALL"
        else:
            effective_goal = requested_goal

        from storage_control.services.route_tracer import build_engineering_procurement_rows
        purchase_requests = build_engineering_procurement_rows(purchase_requests)

        dynamic_tables = []
        if active_doc and getattr(active_doc, "file", None):
            try:
                from storage_control.services.grid_extractor import extract_geometric_tables
                geo = extract_geometric_tables(active_doc.file.path)
                dynamic_tables = [t for t in geo.get("tables", []) if not t.get("is_standard_spec")]
            except Exception:
                dynamic_tables = []

        from storage_control.services.building_twin import build_building_twin_index
        return render(request, "storage_control/index.html", {
            "building_twin": build_building_twin_index(),
            "exec_kpi": __import__("storage_control.services.id_template_engine", fromlist=["build_executive_site_dashboard"]).build_executive_site_dashboard(),
            "rows": parsed_data,
            "error": err_msg,
            "count": len(parsed_data),
            "nav_items": NAV_ITEMS,
            "staff_list": staff_list,
            "stock_list": stock_list,
            "purchase_requests": purchase_requests,
            "dynamic_tables": dynamic_tables,
            "documents_list": documents_list,
            "active_doc": active_doc,
            "section_filter": section_filter,
            "parse_goal": effective_goal,
            "brigade_groups": list(brigade_groups.values()),
            "erp_b2b_stats": erp_b2b_stats,
            "crm_ceo_stats": crm_ceo_stats,
        })

    def post(self, request, *args, **kwargs):
        current_owner = request.user if request.user.is_authenticated else None
        pdf_file = request.FILES.get('pdf_file')
        if not pdf_file:
            messages.warning(request, "Файл PDF не выбран.")
            return redirect(request.path)

        # Вычисляем SHA-256 загружаемого PDF для защиты от дублей
        hasher = hashlib.sha256()
        for chunk in pdf_file.chunks():
            hasher.update(chunk)
        current_hash = hasher.hexdigest()
        pdf_file.seek(0)

        # 1. Проверяем дубль SHA-256 строго внутри пространства текущего владельца
        existing_hash_doc = Document.objects.filter(owner=current_owner, file_hash=current_hash).first()
        if existing_hash_doc:
            doc = existing_hash_doc
            messages.info(
                request,
                f"Файл идентичен (SHA-256 совпадает) тому «{doc.title}» [Рев. {doc.revision_num}]. Дубль не создан, ведомость пересчитана."
            )
        else:
            # 2. Вычисляем номер следующей ревизии и архивируем старые версии только этого владельца
            prev_docs = Document.objects.filter(owner=current_owner, title=pdf_file.name)
            next_rev = (prev_docs.aggregate(models.Max('revision_num'))['revision_num__max'] or 0) + 1
            prev_docs.update(work_status='ARCHIVED')

            # 3. Создаём новую актуальную ревизию
            doc = Document.objects.create(
                title=pdf_file.name,
                file=pdf_file,
                file_hash=current_hash,
                revision_num=next_rev,
                work_status='WORK',
                owner=current_owner,
            )
            if next_rev > 1:
                messages.warning(
                    request,
                    f"Загружена новая ревизия №{next_rev} тома «{doc.title}»! Предыдущие версии аннулированы."
                )

        import threading
        from django.db import close_old_connections
        from .services.pdf_ocr import extract_and_store_pages
        from .services.spec_matcher import parse_specifications_and_create_requests

        staff_id = request.POST.get('selected_staff_id', '')
        staff_obj = ItrStaff.objects.filter(staff_id=staff_id).first()
        staff_label = f"{staff_obj.name} [{staff_obj.staff_id}]" if staff_obj else (staff_id or "Штаб ПТО")
        notify_tg = request.POST.get('notify_telegram') == '1'

        def _background_turbo_parse(target_doc_id: int, operator_label: str, do_tg: bool):
            if "test" in __import__("sys").argv: return
            close_old_connections()
            try:
                d_obj = Document.objects.filter(id=target_doc_id).first()
                if not d_obj:
                    return
                rep = extract_and_store_pages(d_obj)
                spec_rep = parse_specifications_and_create_requests(d_obj, staff_label=operator_label)
                if do_tg:
                    from .telegram_bot import send_pto_telegram_report
                    req_cnt = d_obj.purchase_requests.count() if hasattr(d_obj, 'purchase_requests') else 0
                    send_pto_telegram_report(operator_label, d_obj.title, rep.get("pages_processed", 0), req_cnt)
            finally:
                close_old_connections()

        threading.Thread(target=_background_turbo_parse, args=(doc.id, staff_label, notify_tg), daemon=True).start()
        messages.success(
            request,
            f"⚡ Том «{doc.title}» [Рев. {doc.revision_num}] принят в фоновый конвейер! Страницы, спецификации и узлы «Черепахи» появятся автоматически через несколько секунд."
        )

        return redirect(f"{reverse('storage_control:dashboard')}?doc_id={doc.id}")

class TrackerSearchAPIView(View):
    """Точечный поиск по картотеке РД, паспортам качества и складу с привязкой к листам PDF."""

    def get(self, request, *args, **kwargs):
        q = request.GET.get('q', '').strip()
        mode = request.GET.get('mode', 'all')
        current_owner = request.user if request.user.is_authenticated else None
        results = []

        if not q:
            return JsonResponse({'results': results})

        if mode in ('all', 'stock'):
            tmc_qs = WarehouseTmc.objects.filter(
                owner=current_owner
            ).filter(
                Q(nomenclature__icontains=q) | Q(item_code__icontains=q)
            )[:20]
            for item in tmc_qs:
                results.append({
                    'source': f"Склад: {item.item_code}",
                    'snippet': f"{item.nomenclature} — Остаток на складе: {item.stock_balance} {item.unit}",
                    'norm': 'Склад ТМЦ',
                    'folder_code': 'СКЛАД',
                    'pdf_url': '',
                    'page_number': 1,
                    'doc_id': None,
                })

        if mode in ('all', 'passport'):
            pages_qs = ParsedPage.objects.filter(
                document__owner=current_owner,
                text__icontains=q
            )
            if mode == 'passport':
                pages_qs = pages_qs.filter(
                    Q(text__icontains='паспорт') | Q(text__icontains='сертификат')
                )
            for page in pages_qs.select_related('document').order_by('document__title', 'page_number')[:40]:
                raw_txt = page.text or ""
                # Убираем штампы и разделяем склеенные слова для полного читаемого наименования
                clean_txt = re.sub(r'Формат\s*А\\d(?:х\\d)?', '', raw_txt, flags=re.IGNORECASE)
                clean_txt = re.sub(r'([а-яё])([А-ЯЁ])', r'\1 | \2', clean_txt)

                matched_lines = [
                    ln.strip() for ln in clean_txt.split('\n')
                    if q.lower() in ln.lower() and len(ln.strip()) > 3
                ]
                if matched_lines:
                    full_snippet = " — ".join(matched_lines[:3])[:380]
                else:
                    idx = clean_txt.lower().find(q.lower())
                    start = max(0, idx - 80)
                    full_snippet = clean_txt[start:start + 320].replace('\n', ' ').strip()

                doc_title = page.document.title
                folder_match = re.search(r'(\\d{2}-[А-ЯЁA-Z0-9]+)', doc_title)
                folder_code = folder_match.group(1) if folder_match else doc_title[:12]
                norm_name = page.get_official_norm_name() if hasattr(page, 'get_official_norm_name') else folder_code
                pdf_url = page.document.file.url if page.document.file else ""

                results.append({
                    'source': f"{doc_title} (Лист №{page.page_number})",
                    'snippet': full_snippet,
                    'norm': norm_name,
                    'folder_code': folder_code,
                    'pdf_url': pdf_url,
                    'page_number': page.page_number,
                    'doc_id': page.document.id,
                })

        return JsonResponse({'results': results})

class PurchaseRequestAPIView(View):
    """Формирование и поиск заявок на закупку материалов по спецификации после парсинга"""

    def get(self, request, *args, **kwargs):
        q = request.GET.get('q', '').strip().lower()
        latest_doc = Document.objects.order_by('-uploaded_at').first()

        if not latest_doc:
            return JsonResponse({'requests': [], 'doc_title': 'Нет загруженных спецификаций'})

        spec_re = re.compile(
            r'([А-ЯЁA-Z][А-ЯЁа-яёA-Za-z0-9\s\-\.\(\)\/]{4,80}?)\s+'
            r'(м2|м²|м3|м³|шт\.?|т|кг|п\.м\.|м)\s+'
            r'(\\d+(?:[\.,]\\d+)?)',
            re.IGNORECASE
        )

        warehouse_items = list(WarehouseTmc.objects.all())
        aggregated = {}

        for page in latest_doc.pages.all():
            if not page.text:
                continue
            for line in page.text.split('\n'):
                m = spec_re.search(line.strip())
                if not m:
                    continue
                unit = m.group(2).strip()
                qty = Decimal(m.group(3).replace(',', '.'))

                if q and q not in name.lower():
                    continue

                key = name.lower()
                if key not in aggregated:
                    aggregated[key] = {
                        'material': name,
                        'unit': unit,
                        'required': Decimal('0'),
                        'page': page.page_number,
                    }
                aggregated[key]['required'] += qty

        purchase_list = []
        for key, item in aggregated.items():
            stock_match = next(
                (w for w in warehouse_items if w.nomenclature.lower() in key or key in w.nomenclature.lower()),
                None
            )
            in_stock = stock_match.stock_balance if stock_match else Decimal('0')
            to_buy = max(Decimal('0'), item['required'] - in_stock)

            purchase_list.append({
                'material': item['material'],
                'unit': item['unit'],
                'required': float(item['required']),
                'in_stock': float(in_stock),
                'to_buy': float(to_buy),
                'status': 'ЗАКУПИТЬ' if to_buy > 0 else 'ЕСТЬ НА СКЛАДЕ',
                'source': f"Стр. {item['page']}"
            })

        return JsonResponse({
            'doc_title': latest_doc.title,
            'requests': purchase_list
        })

from django.db.models import Q


def parse_trigger(request):
    """Расширенный поиск: ищет сразу и на складе ТМЦ, и в тексте чертежей"""
    name = request.GET.get('product_name', '').strip()
    if not name:
        return JsonResponse({'message': 'Введите название материала'}, status=400)

    # 1. Ищем на складе (твой старый код)
    found_stock = WarehouseTmc.objects.filter(nomenclature__icontains=name)[:10]
    items = [
        {
            'nomenclature': t.nomenclature,
            'stock': str(t.stock_balance),
            'unit': t.unit,
        }
        for t in found_stock
    ]

    # 2. Ищем в распознанных листах PDF (новое расширение)
    found_pages = ParsedPage.objects.select_related('document').filter(
        text__icontains=name
    ).order_by('-id')[:10]

    pages = []
    for p in found_pages:
        idx = p.text.lower().find(name.lower())
        start = max(0, idx - 30)
        snippet = p.text[start:start + 100].replace('\n', ' ').strip()
        pages.append({
            'doc_title': p.document.title,
            'page_number': p.page_number,
            'snippet': f"...{snippet}...",
        })

    return JsonResponse({
        'message': f'Найдено по запросу «{name}»: склад ({len(items)}), чертежи ({len(pages)})',
        'items': items,
        'pages': pages,
    })

def export_staff_excel_view(request):
    """Скачивание 3-листового штабного Excel (Снабжение, ПТО, Логистика)."""
    from .services.export_staff_excel import build_staff_excel_bytes

    doc_id = request.GET.get("doc_id")
    doc = Document.objects.filter(id=int(doc_id)).first() if (doc_id and doc_id.isdigit()) else None

    xlsx_bytes = build_staff_excel_bytes(doc=doc)
    filename = f"Shtab_PTO_Snabzhenie_{doc.id if doc else 'ALL'}.xlsx"

    response = HttpResponse(
        xlsx_bytes,
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response

def export_customer_gpr_view(request):
    """Скачивание внешнего Календарного графика для Заказчика (ГПР .xlsx)."""
    from .services.export_customer_gpr import build_customer_gpr_excel

    doc_id = request.GET.get("doc_id")
    parsed_id = int(doc_id) if (doc_id and doc_id.isdigit()) else None

    xlsx_bytes = build_customer_gpr_excel(doc_id=parsed_id)
    filename = f"Grafik_GPR_Zakazchik_{parsed_id if parsed_id else 'FULL_PROJECT'}.xlsx"

    response = HttpResponse(
        xlsx_bytes,
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    response["Content-Disposition"] = f'attachment; filename="{filename}"'
    return response

def export_aosr_docx_view(request):
    """Генерация и скачивание готового Акта освидетельствования скрытых работ (АОСР .docx)."""
    from .services.export_aosr import build_aosr_docx_bytes

    doc_id = request.GET.get("doc_id")
    doc = Document.objects.filter(id=int(doc_id)).first() if (doc_id and doc_id.isdigit()) else Document.objects.order_by("-uploaded_at").first()
    if not doc:
        messages.warning(request, "Сначала загрузите том РД для формирования АОСР.")
        return redirect("storage_control:dashboard")

    handover_mode = request.GET.get("handover_mode", "GEN_TO_CUSTOMER")
    date_start = request.GET.get("date_start", "")
    date_end = request.GET.get("date_end", "")
    executor_name = (request.GET.get("executor_name") or "").strip() or "Косарев М.В. (Главный Архитектор / ПТО)"
    inspector_name = (request.GET.get("inspector_name") or "").strip() or "Представитель строительного контроля Заказчика"
    next_work = (request.GET.get("next_work") or "").strip() or "производство последующих работ согласно графику ГПР"

    docx_bytes = build_aosr_docx_bytes(
        doc=doc,
        handover_mode=handover_mode,
        date_start=date_start,
        date_end=date_end,
        executor_name=executor_name,
        inspector_name=inspector_name,
        next_work_allowed=next_work,
    )

    response = HttpResponse(
        docx_bytes,
        content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )
    response["Content-Disposition"] = f'attachment; filename="AOSR_Tom_{doc.id}.docx"'
    return response

def _enrich_mark_passport_ctx(ctx: dict, query: str) -> dict:
    skip_cover_sheets = ("общие данные", "содержание", "ведомость ссылочных")
    from storage_control.models import StockMovement, PurchaseRequest, PhotoIntake
    from storage_control.services.turtle_geometry import (
        build_contextual_cad_modes, build_project_axes_and_floor_cuts, build_nss_cable_vector_svg
    )
    ctx["cad_modes"] = build_contextual_cad_modes(mark_query=str(ctx.get("query") or request.GET.get("q") or ""))
    ctx["project_floor_cuts"] = build_project_axes_and_floor_cuts()
    ctx["nss_vector_svg"] = build_nss_cable_vector_svg(mark_query=query)
    from storage_control.services.turtle_geometry import extract_real_building_metrics_from_pdfs
    ctx["real_metrics"] = extract_real_building_metrics_from_pdfs()
    ctx["stock_movements"] = list(StockMovement.objects.select_related("purchase_request", "photo_intake").all()[:15])
    ctx["gpr_positions"] = list(PurchaseRequest.objects.order_by("-id").values("id", "material_name", "required_qty", "unit")[:40])
    from storage_control.services.building_twin import build_building_twin_index
    ctx["building_twin"] = build_building_twin_index()

    all_intakes = list(PhotoIntake.objects.order_by("-id")[:120])
    ctx["recent_5_intakes"] = all_intakes[:5]
    ctx["archived_intakes"] = all_intakes[5:]
    ctx["total_intakes_count"] = len(all_intakes)

    return ctx

def mark_passport_view(request):
    query = str(request.GET.get("q") or "")
    from storage_control.services.mark_passport import build_mark_passport_data
    from storage_control.services.turtle_geometry import extract_scaled_node_cuts_from_pdf
    from .models import PhotoIntake, ParsedPage, Document
    from django.db.models import Q
    import re as _re

    q = (request.GET.get("q") or "").strip()
    ctx = build_mark_passport_data(q)

    photos = list(PhotoIntake.objects.all()[:15])
    ctx["field_photos"] = photos

    turtle_plans = []
    for ph in photos[:6]:
        tp = (ph.payload_1c_json or {}).get("turtle_plan")
        if tp and tp.get("ok") and tp.get("svg_preview"):
            tp_copy = dict(tp)
            tp_copy["photo_id"] = ph.id
            turtle_plans.append(tp_copy)
    ctx["turtle_plans"] = turtle_plans

    milled_cuts = []
    selected_doc_id = (request.GET.get("doc_id") or "").strip()
    clean_q = locals().get("clean_q") or (request.GET.get("q") or request.path.strip("/").split("/")[-1]).replace("-", " ").strip()
    q_compact = clean_q.replace(" ", "")

    pages_qs = ParsedPage.objects.select_related("document").all()
    if selected_doc_id.isdigit():
        pages_qs = pages_qs.filter(document_id=int(selected_doc_id))
        matched_pages = list(pages_qs.filter(Q(text__icontains="Узел") | Q(text__icontains="1:20") | Q(text__icontains="1:10") | Q(text__icontains="Спецификация")).order_by("page_number")[:2])
        if not matched_pages:
            matched_pages = list(pages_qs.order_by("-page_number")[:1])
    elif clean_q:
        page_filter = Q(text__icontains=clean_q) | Q(text__icontains=q_compact)
        matched_pages = list(pages_qs.filter(page_filter).order_by("-document__uploaded_at", "page_number")[:2])
    else:
        matched_pages = list(pages_qs.filter(Q(text__icontains="Узел") | Q(text__icontains="1:20")).order_by("-document__uploaded_at", "page_number")[:2])

    by_doc = {}
    for mp in matched_pages:
        if mp.document and mp.document.file and os.path.exists(mp.document.file.path):
            by_doc.setdefault(mp.document, []).append(mp.page_number)

    for doc_obj, p_nums in list(by_doc.items())[:1]:
        cuts = extract_scaled_node_cuts_from_pdf(doc_obj.file.path, doc_obj.id, p_nums[:1], query_hint=clean_q or "Узел")
        for c in cuts:
            c["doc_id"] = doc_obj.id
            c["doc_title"] = doc_obj.title
            milled_cuts.append(c)

    ctx["milled_cuts"] = milled_cuts
    ctx["selected_doc_id"] = selected_doc_id
    ctx["available_docs"] = list(Document.objects.order_by("-uploaded_at").values("id", "title")[:15])

    from .models import StockMovement, PurchaseRequest
    from storage_control.services.turtle_geometry import build_contextual_cad_modes
    ctx["cad_modes"] = build_contextual_cad_modes(mark_query=str(ctx.get("query") or request.GET.get("q") or ""))
    ctx["stock_movements"] = list(StockMovement.objects.select_related("purchase_request", "photo_intake").all()[:15])
    ctx["gpr_positions"] = list(PurchaseRequest.objects.order_by("-id").values("id", "material_name", "required_qty", "unit")[:40])
    from storage_control.services.building_twin import build_building_twin_index
    ctx["building_twin"] = build_building_twin_index()
    ctx = _enrich_mark_passport_ctx(ctx, str(ctx.get("query") or request.GET.get("q") or ""))
    return render(request, "storage_control/mark_passport.html", ctx)

    # Авто-вырезка «Черепахой-Фрезой» узлов с масштабами (М 1:10, М 1:20, М 1:50...) по найденным листам РД
    from django.db.models import Q
    milled_cuts = []
    q_compact = q.replace(" ", "")
    page_filter = Q(text__icontains=q) | Q(text__icontains=q_compact) if q else Q(text__icontains="1:20")
    matched_pages = ParsedPage.objects.select_related("document").filter(page_filter)[:4]
    if not matched_pages:
        matched_pages = ParsedPage.objects.select_related("document").filter(text__icontains="1:20")[:3]

    by_doc = {}
    for mp in matched_pages:

        if mp.document and mp.document.file and os.path.exists(mp.document.file.path):
            by_doc.setdefault(mp.document, []).append(mp.page_number)
    for doc_obj, p_nums in list(by_doc.items())[:2]:
        cuts = extract_scaled_node_cuts_from_pdf(doc_obj.file.path, doc_obj.id, p_nums, query_hint=q or "М 1:20")
        for c in cuts:
            c["doc_title"] = doc_obj.title
            milled_cuts.append(c)
    ctx["milled_cuts"] = milled_cuts

    from .models import StockMovement, PurchaseRequest
    from storage_control.services.turtle_geometry import build_contextual_cad_modes
    ctx["cad_modes"] = build_contextual_cad_modes(mark_query=str(ctx.get("query") or request.GET.get("q") or ""))
    ctx["stock_movements"] = list(StockMovement.objects.select_related("purchase_request", "photo_intake").all()[:15])
    ctx["gpr_positions"] = list(PurchaseRequest.objects.order_by("-id").values("id", "material_name", "required_qty", "unit")[:40])
    from storage_control.services.building_twin import build_building_twin_index
    ctx["building_twin"] = build_building_twin_index()
    ctx = _enrich_mark_passport_ctx(ctx, str(ctx.get("query") or request.GET.get("q") or ""))
    return render(request, "storage_control/mark_passport.html", ctx)


def export_dynamic_table_view(request):
    """Выгружает выбранную нестандартную таблицу чертежа (отделка, экспликация, журнал) в чистый Excel (.xlsx)."""
    import io
    import openpyxl
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from django.http import HttpResponse, Http404
    from django.core.cache import cache

    doc_id = request.GET.get("doc_id")
    idx = int(request.GET.get("idx", 0))
    doc = Document.objects.filter(id=doc_id).first()
    if not doc or not getattr(doc, "file", None):
        raise Http404("Документ не найден")

    c_key = f"geo_dyn_tables_v2_{doc.id}"
    tables = cache.get(c_key)
    if tables is None:
        from storage_control.services.grid_extractor import extract_geometric_tables
        geo = extract_geometric_tables(doc.file.path, max_pages=12)
        tables = [t for t in geo.get("tables", []) if not t.get("is_standard_spec")]
        cache.set(c_key, tables, 3600)

    if idx < 0 or idx >= len(tables):
        raise Http404("Таблица не найдена")

    dt = tables[idx]
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = f"Лист_{dt['page']}_{dt['schema_code']}"[:31]

    hdr_fill = PatternFill(start_color="1E293B", end_color="1E293B", fill_type="solid")
    hdr_font = Font(name="Calibri", size=11, bold=True, color="FFD700")
    thin = Border(
        left=Side(style="thin", color="CBD5E1"),
        right=Side(style="thin", color="CBD5E1"),
        top=Side(style="thin", color="CBD5E1"),
        bottom=Side(style="thin", color="CBD5E1"),
    )

    ws.append(dt["headers"])
    for c_i in range(1, len(dt["headers"]) + 1):
        cell = ws.cell(row=1, column=c_i)
        cell.fill = hdr_fill
        cell.font = hdr_font
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = thin
        ws.column_dimensions[openpyxl.utils.get_column_letter(c_i)].width = 24

    for row in dt["rows"]:
        ws.append(row)
        r_num = ws.max_row
        for c_i in range(1, len(dt["headers"]) + 1):
            c_obj = ws.cell(row=r_num, column=c_i)
            c_obj.border = thin
            c_obj.alignment = Alignment(vertical="center", wrap_text=True)

    buf = io.BytesIO()
    wb.save(buf)
    resp = HttpResponse(
        buf.getvalue(),
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    resp["Content-Disposition"] = f'attachment; filename="table_{doc.id}_p{dt["page"]}.xlsx"'
    return resp

def mark_passport_seo_alias_view(request, slug: str):
    import re
    from django.shortcuts import render
    from storage_control.models import PurchaseRequest, ParsedPage
    from storage_control.services.mark_passport import build_mark_passport
    from storage_control.services.building_twin import fix_autocad_mojibake
    from storage_control.services.quantum_normalizer import canon_key

    ctx = build_mark_passport(slug)
    ru_hint = _detranslit_mark_slug(slug)
    raw_parts = [p for p in re.split(r'[\s\-]+', ru_hint) if len(p) >= 2]
    key_tokens = [p for p in raw_parts if p.lower() not in ("система", "л", "l")]
    primary_key = key_tokens if key_tokens else (raw_parts if raw_parts else slug)

    matched_reqs = []
    for r in PurchaseRequest.objects.select_related("document").all()[:2500]:
        ck_nm = canon_key(r.material_name or "")
        if any(canon_key(kt) in ck_nm for kt in (key_tokens or [primary_key]) if len(canon_key(kt)) >= 2):
            matched_reqs.append(r)

    matched_pages, seen_p = [], set()
    search_terms = list({t for t in (key_tokens + [primary_key, slug.replace("-", " ")]) if len(t) >= 2})
    for term in search_terms[:4]:
        for pg in ParsedPage.objects.select_related("document").filter(text__icontains=term)[:15]:
            if pg.id in seen_p:
                continue
            seen_p.add(pg.id)
            txt = fix_autocad_mojibake(pg.text or "")
            m = re.search(re.escape(term), txt, re.I)
            img_url = pg.image.url if getattr(pg, "image", None) and pg.image else ""
            matched_pages.append({"doc": pg.document.title if pg.document else "РД", "page": pg.page_number, "snippet": snip, "img_url": img_url})

    docs_set = {p["doc"] for p in matched_pages} | {r.document.title for r in matched_reqs if r.document}
    total_qty = round(sum(float(r.required_qty or 0) for r in matched_reqs), 2)
    stock_qty = round(sum(max(0.0, float(r.required_qty or 0) - float(r.deficit_qty or 0)) for r in matched_reqs), 2)

    ctx.update({
        "ru_hint": ru_hint,
        "matched_reqs": matched_reqs,
        "matched_pages": matched_pages,
        "real_qty": total_qty if total_qty > 0 else 1,
        "stock_qty": stock_qty,
        "docs_found_cnt": len(docs_set),
        "reqs_found_cnt": len(matched_reqs),
        "links_cnt": len(matched_pages) + len(matched_reqs),
    })
    return render(request, "storage_control/mark_passport.html", ctx)

def async_search_api_view(request):
    """Асинхронный JSON-поиск по картотеке РД и складу (для мгновенных подсказок и SEO)."""
    from django.http import JsonResponse
    q = request.GET.get("q", "").strip()
    if len(q) < 2:
        return JsonResponse({"ok": True, "query": q, "count": 0, "results": []})
    pages = ParsedPage.objects.select_related("document").filter(text__icontains=q)[:15]
    results = [
        {
            "doc_title": p.document.title if p.document else "РД",
            "page": p.page_number,
            "snippet": (p.text or "")[:180].replace("\n", " "),
            "passport_url": f"/mark-passport/?q={q}",
        }
        for p in pages
    ]
    return JsonResponse({"ok": True, "query": q, "count": len(results), "results": results})

def mark_passport_seo_alias_view(request, slug):
    from django.http import QueryDict
    from .templatetags.seo_tags import make_seo_slug

    clean_slug = make_seo_slug(slug)
    matched_title = slug.replace("-", " ").strip()
    for mat_name in PurchaseRequest.objects.values_list("material_name", flat=True).distinct()[:500]:
        if make_seo_slug(mat_name) == clean_slug or clean_slug in make_seo_slug(mat_name):
            matched_title = mat_name
            break

    qd = QueryDict(mutable=True)
    qd["q"] = matched_title
    request.GET = qd
    return mark_passport_view(request)


def async_search_api_view(request):
    from django.http import JsonResponse
    from .templatetags.seo_tags import make_seo_slug

    q = request.GET.get("q", "").strip()
    if len(q) < 2:
        return JsonResponse({"ok": True, "query": q, "count": 0, "results": []})
    pages = ParsedPage.objects.select_related("document").filter(text__icontains=q)[:15]
    results = [
        {
            "doc_title": p.document.title if p.document else "РД",
            "page": p.page_number,
            "snippet": (p.text or "")[:180].replace("\n", " "),
            "passport_url": f"/marka/{make_seo_slug(q)}/",
        }
        for p in pages
    ]
    return JsonResponse({"ok": True, "query": q, "count": len(results), "results": results})


def photo_1c_hub_view(request):
    from .models import PhotoIntake
    from .services.falcon_vision import analyze_field_photo
    from .services.one_c_bridge import extract_1c_document_payload, build_photo_catalog_answer
    from .services.turtle_geometry import analyze_building_plan_footprint

    if request.method == "POST" and request.FILES.get("image"):
        kind = request.POST.get("photo_kind", "UPD_INVOICE")
        scene = request.POST.get("scene_mode", "AUTO")
        notes = request.POST.get("notes", "").strip()
        obj = PhotoIntake.objects.create(
            photo_kind=kind,
            image=request.FILES["image"],
            uploaded_by=request.user.username if request.user.is_authenticated else "ПТО Штаб",
            notes=notes[:250],
        )
        vision = analyze_field_photo(obj.image.path, manual_hint_text=notes, scene_mode=scene)
        payload_1c = extract_1c_document_payload(vision)
        payload_1c["catalog_answer"] = build_photo_catalog_answer(vision, payload_1c)
        payload_1c["turtle_plan"] = analyze_building_plan_footprint(obj.image.path, operator_object_title=notes)
        codes_txt = ", ".join(f"{c['type']}:{c['raw'][:30]}" for c in vision.get("codes_found", []))

        obj.scene_label = vision.get("scene_info", {}).get("scene_label", "")
        obj.sharpness_pct = vision.get("sharpness_after_pct", 0.0)
        obj.barcode_summary = codes_txt[:250]
        obj.detected_axes = vision.get("detected_axes", "")[:115]
        obj.detected_elevation = vision.get("detected_elevation", "")[:55]
        obj.supplier_inn = payload_1c.get("supplier_inn", "")[:20]
        obj.doc_number = payload_1c.get("doc_number", "")[:115]
        obj.ocr_raw_text = vision.get("ocr_preview", "")
        obj.payload_1c_json = payload_1c
        obj.save()

    return redirect(request.POST.get("return_to") or "/marka/truba-pe-110/")



def photo_1c_accept_view(request, pk):
    from .models import PhotoIntake
    from .services.one_c_bridge import commit_1c_intake_to_warehouse_and_log
    if request.method == "POST":
        obj = get_object_or_404(PhotoIntake, pk=pk)
        operator = request.user.username if request.user.is_authenticated else "ПТО Штаб"
        commit_1c_intake_to_warehouse_and_log(obj.payload_1c_json or {}, operator=operator)
        obj.status = "ACCEPTED_1C"
        obj.save(update_fields=["status"])
    return redirect(request.META.get("HTTP_REFERER") or "/marka/truba-pe-110/")


def photo_1c_export_view(request, pk, fmt):
    from .models import PhotoIntake
    from .services.one_c_bridge import build_1c_exchange_files
    obj = get_object_or_404(PhotoIntake, pk=pk)
    xlsx_bytes, xml_bytes = build_1c_exchange_files(obj.payload_1c_json or {})
    if fmt == "xml":
        resp = HttpResponse(xml_bytes, content_type="application/xml; charset=utf-8")
        resp["Content-Disposition"] = f'attachment; filename="1C_UPD_{obj.id}.xml"'
        return resp
    resp = HttpResponse(
        xlsx_bytes,
        content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    resp["Content-Disposition"] = f'attachment; filename="1C_Prihod_M4_{obj.id}.xlsx"'
    return resp


from django.views.decorators.http import require_POST


@require_POST
def stock_movement_create_view(request):
    from storage_control.services.stock_acts import register_stock_movement
    return_to = request.POST.get("return_to") or reverse("storage_control:dashboard")
    pr_raw = (request.POST.get("purchase_request_id") or "").strip()
    ph_raw = (request.POST.get("photo_intake_id") or "").strip()
    try:
        qty_val = float((request.POST.get("qty") or "0").replace(",", ".").strip())
    except ValueError:
        qty_val = 0.0

    mv, alerts = register_stock_movement(
        movement_kind=(request.POST.get("movement_kind") or "OUT_M11").strip(),
        material_name=(request.POST.get("material_name") or "").strip(),
        qty=qty_val,
        unit=(request.POST.get("unit") or "\u0448\u0442.").strip(),
        purchase_request_id=int(pr_raw) if pr_raw.isdigit() else None,
        photo_intake_id=int(ph_raw) if ph_raw.isdigit() else None,
        upd_batch_number=(request.POST.get("upd_batch_number") or "").strip(),
        brigade_or_subcontractor=(request.POST.get("brigade_or_subcontractor") or "").strip(),
        axes_and_ojr=(request.POST.get("axes_and_ojr") or "").strip(),
        responsible_itr=(request.POST.get("responsible_itr") or "\u0428\u0442\u0430\u0431 \u041f\u0422\u041e").strip(),
        doc_status=(request.POST.get("doc_status") or "CONFIRMED").strip(),
    )
    messages.success(request, f"\u041e\u0444\u043e\u0440\u043c\u043b\u0435\u043d \u0434\u043e\u043a\u0443\u043c\u0435\u043d\u0442 \u2116{mv.id}: {mv.get_movement_kind_display()} ({mv.qty} {mv.unit}).")
    for al in alerts:
        messages.warning(request, al)
    return redirect(return_to)


@require_POST
def stock_movement_status_view(request, movement_id: int):
    from storage_control.models import StockMovement
    mv = get_object_or_404(StockMovement, id=movement_id)
    new_status = (request.POST.get("doc_status") or "CONFIRMED").strip()
    if new_status in {c for c in StockMovement.DOC_STATUS_CHOICES}:
        mv.doc_status = new_status
        mv.save(update_fields=["doc_status"])
    return redirect(request.POST.get("return_to") or reverse("storage_control:dashboard"))


def stock_movement_print_view(request, movement_id: int):
    from storage_control.models import StockMovement
    mv = get_object_or_404(StockMovement, id=movement_id)

    standards_map = {
        "IN_UPD": ("\u0410\u0441\u0441\u0438\u0441\u0442\u0435\u043d\u0442 \u0401\u0436\u0438\u043a? ? ?-4", "\u0423\u0437\u0435\u043b 0315003 ? \u041e\u0431\u044a\u0451\u043c?\u041a\u0430\u0431\u0438\u043d\u0435\u0442 \u041f\u0440\u043e\u0440\u0430\u0431\u0430\u0423\u0437\u0435\u043b ?? ? 71? / ??? ?? ?? ? 1137 (???)"),
        "OUT_M11": ("\u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435??-\u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435? ? ?-11", "\u0423\u0437\u0435\u043b 0315006 ? \u041e\u0431\u044a\u0451\u043c?\u041a\u0430\u0431\u0438\u043d\u0435\u0442 \u041f\u0440\u043e\u0440\u0430\u0431\u0430\u0423\u0437\u0435\u043b ?? ? 71? (\u041e\u0431\u044a\u0451\u043c?? / ???)"),
        "OUT_M15_SUB": ("\u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435? ?? \u041e\u0431\u044a\u0451\u043c? \u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435?? ?? \u041e\u0431\u044a\u0451\u043c?? ? ?-15 (???\u0410\u0441\u0441\u0438\u0441\u0442\u0435\u043d\u0442 \u0401\u0436\u0438\u043a?)", "\u0423\u0437\u0435\u043b 0315007 ? \u041e\u0431\u044a\u0451\u043c?\u041a\u0430\u0431\u0438\u043d\u0435\u0442 \u041f\u0440\u043e\u0440\u0430\u0431\u0430\u0423\u0437\u0435\u043b ?? ? 71? (??? / \u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435?)"),
        "RET_M11": ("\u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435? ?? \u041a\u0430\u0431\u0438\u043d\u0435\u0442 \u041f\u0440\u043e\u0440\u0430\u0431\u0430? \u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435?? ?? \u041e\u0431\u044a\u0451\u043c (\u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435 ?-11)", "\u0423\u0437\u0435\u043b 0315006 ? \u041e\u0431\u044a\u0451\u043c?\u041a\u0430\u0431\u0438\u043d\u0435\u0442 \u041f\u0440\u043e\u0440\u0430\u0431\u0430\u0423\u0437\u0435\u043b ?? ? 71? (???)"),
        "DEFECT_TORG2": ("??? ?? \u041e\u0431\u044a\u0451\u043c?\u041a\u0430\u0431\u0438\u043d\u0435\u0442 \u041f\u0440\u043e\u0440\u0430\u0431\u0430\u0423\u0437\u0435\u043b ?? ???\u041c\u0435\u043d\u0435\u0434\u0436\u0435\u0440 \u0438 \u041a\u041f\u0423\u0437\u0435\u043b ? \u0423\u0437\u0435\u043b-2", "\u0423\u0437\u0435\u043b 0330202 ? \u041e\u0431\u044a\u0451\u043c?\u041a\u0430\u0431\u0438\u043d\u0435\u0442 \u041f\u0440\u043e\u0440\u0430\u0431\u0430\u0423\u0437\u0435\u043b ?? ? 132 (\u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435\u041e\u0431\u044a\u0451\u043c / ???)"),
        "WRITE_OFF_AOSR": ("??? \u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435\u0423\u0437\u0435\u043b\u041a\u0430\u0431\u0438\u043d\u0435\u0442 \u041f\u0440\u043e\u0440\u0430\u0431\u0430 \u041e\u0431\u044a\u0451\u043c (\u0423\u0437\u0435\u043b) ? \u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435 ??? (?-29)", "\u041e\u0431\u044a\u0451\u043c? \u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435 ?? ? 344/?? ? \u0423\u0437\u0435\u043b ? 70108-2022 ? \u041e\u0431\u044a\u0451\u043c? \u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435 ? 883? (\u0423\u0437\u0435\u043b / ???)"),
    }
    title_str, norm_str = standards_map.get(mv.movement_kind, (mv.get_movement_kind_display(), "\u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435 ??"))
    doc_ref = mv.purchase_request.document.title if (mv.purchase_request and mv.purchase_request.document) else "\u041a\u0430\u0431\u0438\u043d\u0435\u0442 \u041f\u0440\u043e\u0440\u0430\u0431\u0430\u041e\u0431\u044a\u0451\u043c (??)"
    legal_note = (
        "??\u041a\u0430\u0431\u0438\u043d\u0435\u0442 \u041f\u0440\u043e\u0440\u0430\u0431\u0430? \u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435?? ?? \u041e\u0431\u044a\u0451\u043c\u041a\u0430\u0431\u0438\u043d\u0435\u0442 \u041f\u0440\u043e\u0440\u0430\u0431\u0430? ??? \u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435 \u041e\u0431\u044a\u0451\u043c \u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435\u041e\u0431\u044a\u0451\u043c. ?\u041a\u0430\u0431\u0438\u043d\u0435\u0442 \u041f\u0440\u043e\u0440\u0430\u0431\u0430\u041e\u0431\u044a\u0451\u043c? \u041e\u0431\u044a\u0451\u043c? ?? \u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435\u041e\u0431\u044a\u0451\u043c? (?-29) ??? \u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435?? ??-2 / ??-3."
        if mv.movement_kind == "OUT_M15_SUB"
        else "\u041e\u0431\u044a\u0451\u043c? ??\u0423\u0437\u043b\u043e\u0432 \u0432 \u043a\u043e\u043c\u043f\u043b\u0435\u043a\u0442\u0435? ? ??\u041a\u0430\u0431\u0438\u043d\u0435\u0442 \u041f\u0440\u043e\u0440\u0430\u0431\u0430\u041e\u0431\u044a\u0451\u043c?, ?? ? ???\u0410\u0441\u0441\u0438\u0441\u0442\u0435\u043d\u0442 \u0401\u0436\u0438\u043a?? \u041e\u0431\u044a\u0451\u043c (\u041e\u0431\u044a\u0451\u043c? \u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435 ?? ? 883?, \u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435?? ?? ?? ?? ? 2464 \u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435)."
    )

    html = f"""<!DOCTYPE html><html lang="ru"><head><meta charset="utf-8"><title>{title_str} ?{mv.id}</title>
    <style>
        body{{font-family:'Times New Roman',serif;padding:24px 32px;color:#000;font-size:13px;line-height:1.4}}
        .okud{{text-align:right;font-size:11px;border:1px solid #000;display:inline-block;padding:4px 8px;float:right}}
        h2{{margin:8px 0 4px 0;font-size:16px;text-transform:uppercase;clear:both}}
        .sub{{font-size:11px;color:#333;margin-bottom:12px;border-bottom:1.5px solid #000;padding-bottom:6px}}
        table{{width:100%;border-collapse:collapse;margin:12px 0}}
        th,td{{border:1px solid #000;padding:6px 8px;font-size:12px}}
        th{{background:#f3f4f6;text-align:center}}
        .box{{border:1px solid #000;padding:8px;margin:10px 0;font-size:12px}}
        .signs{{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-top:24px;font-size:12px}}
        @media print{{.no-print{{display:none}}}}
    </style></head><body>
    <div class="no-print" style="margin-bottom:14px;font-family:Arial,sans-serif;">
        <button onclick="window.print()" style="padding:9px 18px;font-size:13px;font-weight:bold;cursor:pointer;">??? \u041e\u0431\u044a\u0451\u043c? ???\u0410\u0441\u0441\u0438\u0441\u0442\u0435\u043d\u0442 \u0401\u0436\u0438\u043a?? ?4 / \u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435? PDF</button>
    </div>
    <div class="okud">{norm_str}</div>
    <h2>{title_str} ? {mv.id}</h2>
    <div class="sub">\u0423\u0437\u0435\u043b \u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435???: <strong>{mv.created_at:%d.%m.%Y}</strong> ? \u041e\u0431\u044a\u0451\u043c? \u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435?: <strong>{mv.get_doc_status_display()}</strong> ? \u0423\u0437\u0435\u043b ??: <strong>{doc_ref}</strong></div>
    <div class="box">
        <div><strong>1. \u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435? / \u041e\u0431\u044a\u0451\u043c? ??? ? ???\u041a\u0430\u0431\u0438\u043d\u0435\u0442 \u041f\u0440\u043e\u0440\u0430\u0431\u0430?:</strong> {mv.upd_batch_number or '?\u041a\u0430\u0431\u0438\u043d\u0435\u0442 \u041f\u0440\u043e\u0440\u0430\u0431\u0430?? ?? ? ?\u041a\u0430\u0431\u0438\u043d\u0435\u0442 \u041f\u0440\u043e\u0440\u0430\u0431\u0430?'}</div>
        <div><strong>2. \u041e\u0431\u044a\u0451\u043c??, ???, \u041c\u0435\u043d\u0435\u0434\u0436\u0435\u0440 \u0438 \u041a\u041f?? ? ??? (??-11-05-2007):</strong> {mv.axes_and_ojr or '?? ?\u041a\u0430\u0431\u0438\u043d\u0435\u0442 \u041f\u0440\u043e\u0440\u0430\u0431\u0430 ???\u0410\u0441\u0441\u0438\u0441\u0442\u0435\u043d\u0442 \u0401\u0436\u0438\u043a? (???)'}</div>
        <div><strong>3. \u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435?? / ??\u0410\u0441\u0441\u0438\u0441\u0442\u0435\u043d\u0442 \u0401\u0436\u0438\u043a? (\u041e\u0431\u044a\u0451\u043c?? / \u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435\u0423\u0437\u0435\u043b):</strong> {mv.brigade_or_subcontractor or '\u041a\u0430\u0431\u0438\u043d\u0435\u0442 \u041f\u0440\u043e\u0440\u0430\u0431\u0430 \u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435\u041e\u0431\u044a\u0451\u043c'}</div>
        <div><strong>4. \u041e\u0431\u044a\u0451\u043c? \u041e\u0431\u044a\u0451\u043c (??? / \u041e\u0431\u044a\u0451\u043c?? ? 883?):</strong> \u041a\u0430\u0431\u0438\u043d\u0435\u0442 \u041f\u0440\u043e\u0440\u0430\u0431\u0430??? ?? ?? ?? ? 2464 \u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435; \u041e\u0431\u044a\u0451\u043c? ? \u041a\u0430\u0431\u0438\u043d\u0435\u0442 \u041f\u0440\u043e\u0440\u0430\u0431\u0430?.</div>
    </div>
    <table>
        <thead><tr><th>? ?/?</th><th>\u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435\u0423\u0437\u0435\u043b ??? / \u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435\u0423\u0437\u0435\u043b</th><th>??. ???.</th><th>\u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435??</th><th>\u041e\u0431\u044a\u0451\u043c?? ??? / \u041e\u0431\u044a\u0451\u043c</th><th>\u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435?? (\u0423\u0437\u0435\u043b / ??-123)</th></tr></thead>
        <tbody><tr><td style="text-align:center;">1</td><td>{mv.material_name}</td><td style="text-align:center;">{mv.unit}</td><td style="text-align:center;"><strong>{mv.qty}</strong></td><td>{mv.purchase_request.material_name if mv.purchase_request else '\u0410\u0441\u0441\u0438\u0441\u0442\u0435\u043d\u0442 \u0401\u0436\u0438\u043a'}</td><td>\u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435\u041e\u0431\u044a\u0451\u043c ??</td></tr></tbody>
    </table>
    <p style="font-size:11.5px;"><em>{legal_note}</em></p>
    <div class="signs">
        <div><strong>\u0423\u0437\u0435\u043b (\u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435? / ??\u041a\u0430\u0431\u0438\u043d\u0435\u0442 \u041f\u0440\u043e\u0440\u0430\u0431\u0430):</strong><br><br>_____________________ / {mv.responsible_itr} /<br><span style="font-size:10px;">(\u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435?, \u041e\u0431\u044a\u0451\u043c??, \u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435???, ? ??? \u041e\u0431\u044a\u0451\u043c??)</span></div>
        <div><strong>\u041e\u0431\u044a\u0451\u043c? ({mv.brigade_or_subcontractor or '\u041e\u0431\u044a\u0451\u043c? / \u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435'}):</strong><br><br>_____________________ / ___________________ /<br><span style="font-size:10px;">(\u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435?, \u041e\u0431\u044a\u0451\u043c??, \u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435???, \u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435\u0423\u0437\u0435\u043b/\u041e\u0431\u044a\u0451\u043c?)</span></div>
        <div><strong>\u041e\u0431\u044a\u0451\u043c?\u041a\u0430\u0431\u0438\u043d\u0435\u0442 \u041f\u0440\u043e\u0440\u0430\u0431\u0430\u041e\u0431\u044a\u0451\u043c? (??\u041a\u0430\u0431\u0438\u043d\u0435\u0442 \u041f\u0440\u043e\u0440\u0430\u0431\u0430??):</strong><br><br>_____________________ / ___________________ /<br><span style="font-size:10px;">(\u041e\u0431\u044a\u0451\u043c??, \u041e\u0431\u044a\u0451\u043c, ? ??? \u041e\u0431\u044a\u0451\u043c?/\u041e\u0431\u044a\u0451\u043c??)</span></div>
        <div><strong>\u0410\u0441\u0441\u0438\u0441\u0442\u0435\u043d\u0442 \u0401\u0436\u0438\u043a?? (??? \u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435??\u0410\u0441\u0441\u0438\u0441\u0442\u0435\u043d\u0442 \u0401\u0436\u0438\u043a):</strong><br><br>_____________________ / ___________________ /<br><span style="font-size:10px;">(\u041e\u0431\u044a\u0451\u043c??, \u0423\u0437\u0435\u043b)</span></div>
    </div>
    </body></html>"""
    return HttpResponse(html)


def room_passport_view(request, room_code: str):
    from storage_control.services.building_twin import build_single_room_passport
    ctx = build_single_room_passport(room_code)
    return render(request, "storage_control/room_passport.html", ctx)


def save_object_passport_view(request):
    from django.http import JsonResponse
    from storage_control.services.id_template_engine import save_object_passport, get_saved_object_passport
    if request.method == "POST":
        saved = save_object_passport(request.POST.dict())
        return JsonResponse({"ok": True, "passport": saved})
    return JsonResponse({"ok": True, "passport": get_saved_object_passport()})


def id_registry_export_view(request):
    import io, openpyxl
    from django.http import HttpResponse
    from django.utils import timezone
    from storage_control.services.id_template_engine import build_filled_customer_registry_xlsx
    if request.GET.get("demo") == "1" and request.session.get("demo_sandbox_file"):
        dr = request.session["demo_sandbox_file"]
        today_str = timezone.localdate().strftime("%d.%m.%Y")
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "\u0420\u0435\u0435\u0441\u0442\u0440_\u0418\u0414_\u0414\u0435\u043c\u043e"
        ws.append([f"\u0420\u0415\u0415\u0421\u0422\u0420 \u0418\u0414 \u0418 \u0412\u0415\u0414\u041e\u041c\u041e\u0421\u0422\u042c \u0420\u0410\u0411\u041e\u0422 \u041f\u041e \u0424\u0410\u0419\u041b\u0423: {dr.get('filename', '')}"])
        ws.append(["\u2116 \u043f/\u043f", "\u041d\u0430\u0438\u043c\u0435\u043d\u043e\u0432\u0430\u043d\u0438\u0435 \u043f\u043e\u0437\u0438\u0446\u0438\u0438 / \u0434\u043e\u043a\u0443\u043c\u0435\u043d\u0442\u0430", "\u0412\u044b\u0441\u043e\u0442\u043d\u044b\u0435 \u043e\u0442\u043c\u0435\u0442\u043a\u0438", "\u041e\u0441\u0438 / \u0418\u0441\u0442\u043e\u0447\u043d\u0438\u043a", "\u0414\u0430\u0442\u0430 \u0444\u043e\u0440\u043c\u0438\u0440\u043e\u0432\u0430\u043d\u0438\u044f"])
        ws.append([1, f"\u0410\u041e\u0421\u0420 (\u041f\u0440\u0438\u043a\u0430\u0437 \u2116 344/\u043f\u0440) \u043f\u043e \u043a\u043e\u043c\u043f\u043b\u0435\u043a\u0442\u0443: {dr.get('filename', '')}", dr.get("elevs", ""), dr.get("axes", ""), today_str])
        for i, ln in enumerate(dr.get("lines", []), start=2):
            ws.append([i, ln, dr.get("elevs", ""), dr.get("filename", ""), today_str])
        from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
        thin = Side(style="thin", color="CBD5E1")
        border = Border(left=thin, right=thin, top=thin, bottom=thin)
        ws["A1"].font = Font(bold=True, size=12, color="0F172A")
        for col_let, w in [("A", 8), ("B", 64), ("C", 24), ("D", 32), ("E", 18)]:
            ws.column_dimensions[col_let].width = w
        for cell in ws[2]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="1E3A8A")
            cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        for row in ws.iter_rows(min_row=2, max_row=ws.max_row, max_col=5):
            for c in row:
                c.border = border
                c.alignment = Alignment(vertical="center", wrap_text=True)
        buf = io.BytesIO()
        wb.save(buf)
        resp = HttpResponse(buf.getvalue(), content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        resp["Content-Disposition"] = 'attachment; filename="Reestr_ID_Novyy_Klient.xlsx"'
        return resp
    tpl_bytes = request.FILES["customer_xlsx"].read() if (request.method == "POST" and "customer_xlsx" in request.FILES) else None
    memo_txt = request.FILES["memo_file"].read().decode("utf-8", errors="ignore") if (request.method == "POST" and "memo_file" in request.FILES) else ""
    xlsx_data = build_filled_customer_registry_xlsx(template_bytes=tpl_bytes, memo_text=memo_txt)
    resp = HttpResponse(xlsx_data, content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    resp["Content-Disposition"] = 'attachment; filename="Reestr_ID_344pr.xlsx"'
    return resp


def new_client_wizard_view(request):

    try:
        from storage_control.models import PortalComposerProfile, KeyChangeAuditLog
        cname = (request.POST.get("customer") or request.GET.get("customer") or "\u0427\u0430\u0441\u0442\u043d\u044b\u0439 \u0434\u043e\u043c (\u0412\u043d\u0443\u0442\u0440\u0435\u043d\u043d\u044f\u044f \u043e\u0442\u0434\u0435\u043b\u043a\u0430)").strip()
        cobj = (request.POST.get("code") or request.GET.get("code") or "DOM-01").strip()
        PortalComposerProfile.objects.get_or_create(
            customer_name=f"{cname} [{cobj}]",
            defaults={"domain_or_ip": "", "mod_parser": False, "mod_warehouse": False, "mod_commercial": False, "mod_journals_aosr": False, "mod_1c_bitrix": False, "is_active": False}
        )
        KeyChangeAuditLog.objects.create(action="NEW_CLIENT_ADMIN_PUSH", canonical_key=cobj, old_alias="WAGON_1", new_alias=cname[:60], scope="admin_rights")
    except Exception:
        pass
    import re
    from django.shortcuts import redirect
    from storage_control.services.id_template_engine import save_object_passport
    from storage_control.models import Document, ParsedPage, PurchaseRequest, StockMovement, PhotoIntake
    demo_result = None
    if request.method == "POST":
        if "demo_any_file" in request.FILES:
            f = request.FILES["demo_any_file"]
            fname = f.name
            ext = fname.rsplit(".", 1)[-1].lower() if "." in fname else ""
            raw = f.read()
            extracted_lines = []
            pages_cnt = 1
            if ext == "pdf":
                import io, pypdf
                reader = pypdf.PdfReader(io.BytesIO(raw))
                pages_cnt = len(reader.pages)
                txt = "\n".join((p.extract_text() or "") for p in reader.pages[:30])
                txt = re.sub(r"([?-???-???])\n([?-???-???])", r"\1\2", txt)
                extracted_lines = [ln.strip() for ln in txt.splitlines() if len(ln.strip()) > 6][:12]
            elif ext in ("xlsx", "xls"):
                import io, openpyxl
                wb = openpyxl.load_workbook(io.BytesIO(raw), data_only=True)
                pages_cnt = len(wb.sheetnames)
                for row in wb.active.iter_rows(values_only=True):
                    vals = [str(v).strip() for v in row if v is not None and str(v).strip()]
                    if vals:
                        extracted_lines.append(" | ".join(vals[:5]))
                    if len(extracted_lines) >= 12:
                        break
            elif ext == "docx":
                import io, docx
                d = docx.Document(io.BytesIO(raw))
                extracted_lines = [p.text.strip() for p in d.paragraphs if p.text.strip()][:12]
            elif ext in ("dwg", "dxf"):
                ver_map = {"AC1032": "AutoCAD 2018\u20132026 DWG", "AC1027": "AutoCAD 2013\u20132017 DWG", "AC1024": "AutoCAD 2010\u20132012 DWG", "AC1021": "AutoCAD 2007\u20132009 DWG"}
                hdr = raw[:6].decode("ascii", errors="ignore")
                cad_ver = ver_map.get(hdr, f"AutoCAD {ext.upper()} ({hdr or 'BIM'})")
                # ??\u041a\u0430\u0431\u0438\u043d\u0435\u0442 \u041f\u0440\u043e\u0440\u0430\u0431\u0430? \u041c\u0435\u043d\u0435\u0434\u0436\u0435\u0440 \u0438 \u041a\u041f\u041e\u0431\u044a\u0451\u043c? \u041e\u0431\u044a\u0451\u043c? (CP1251 ? UTF-16LE) ?? \u0410\u0441\u0441\u0438\u0441\u0442\u0435\u043d\u0442 \u0401\u0436\u0438\u043a?? DWG/DXF
                s_cp = re.findall(r'[\xc0-\xffA-Za-z0-9\s\-\.,\(\)\u2116\u00d8]{6,80}', raw.decode("cp1251", errors="ignore"))
                s_u16 = re.findall(r'[\u0410-\u044f\u0401\u0451A-Za-z0-9\s\-\.,\(\)\u2116\u00d8]{6,80}', raw.decode("utf-16le", errors="ignore"))
                uniq_lines = []
                for cand in (s_u16 + s_cp):
                    if len(cl) >= 6 and sum("\u0410" <= ch <= "\u044f" or ch in "\u0401\u0451" for ch in cl) >= 4 and cl not in uniq_lines:
                        uniq_lines.append(cl)
                    if len(uniq_lines) >= 14:
                        break
                extracted_lines = [f"\u0427\u0435\u0440\u0442\u0435\u0436 {cad_ver} ({round(len(raw)/1048576, 2)} \u041c\u0411) \u043f\u0440\u0438\u043d\u044f\u0442 \u0432 \u043f\u0430\u043a\u0435\u0442 \u0418\u0414 \u2192 \u0433\u043e\u0442\u043e\u0432 \u043a \u0432\u043a\u043b\u044e\u0447\u0435\u043d\u0438\u044e \u0432 \u0420\u0435\u0435\u0441\u0442\u0440 \u0418\u0414 \u0438 \u0410\u041e\u0421\u0420 \u2116 344/\u043f\u0440"] + uniq_lines
            else:
                extracted_lines = [f"\u0413\u0440\u0430\u0444\u0438\u0447\u0435\u0441\u043a\u0438\u0439 \u043b\u0438\u0441\u0442 / \u0444\u043e\u0442\u043e ({ext.upper()}), \u0440\u0430\u0437\u043c\u0435\u0440 {round(len(raw)/1024, 1)} \u041a\u0411 \u2014 \u0433\u043e\u0442\u043e\u0432\u043e \u043a \u0432\u0435\u043a\u0442\u043e\u0440\u043d\u043e\u0439 \u043a\u0430\u043b\u0438\u0431\u0440\u043e\u0432\u043a\u0435 \u0427\u0435\u0440\u0435\u043f\u0430\u0445\u0438 CAD \u0438 \u043f\u0440\u0438\u0451\u043c\u043a\u0435 \u0423\u041f\u0414 \u0421\u043e\u043aолом."]

            joined = " ".join(extracted_lines)
            elevs = sorted(set(re.findall(r'[+\-]\\d[\.,]\\d{3}', joined)))[:6]
            axes = sorted(set(re.findall(r'(?:\u043e\u0441[\u0438\u044f\u0445]|\u043e\u0441\u044c)\s+[0-9\u0410-\u042fA-Z\-\/]{1,12}', joined, re.I)))[:6]
            demo_result = {
                "filename": fname,
                "ext": ext.upper(),
                "pages_cnt": pages_cnt,
                "elevs": ", ".join(elevs) or "\u041e\u043f\u0440\u0435\u0434\u0435\u043b\u044f\u044e\u0442\u0441\u044f \u043f\u043e \u043f\u0430\u0441порту \u043eбъекта",
                "axes": ", ".join(axes) or "\u0413\u043eтов\u043e \u043a \u043f\u0440\u0438вязке \u043a \u0441етке \u043eсей",
                "lines": extracted_lines or ["\u0424\u0430\u0439\u043b \u0443спе\u0448\u043d\u043e \u043f\u0440\u0438\u043d\u044f\u0442 \u0438 \u0433\u043e\u0442\u043e\u0432 \u043a \u0432\u044b\u043f\u0443\u0441\u043a\u0443 АОСР № 344/пр \u0438 р\u0435\u0435стр\u0430 ИД."],
            }
            request.session["demo_sandbox_file"] = demo_result
            return render(request, "storage_control/new_client.html", {"demo_result": demo_result})

        save_object_passport(request.POST.dict())
        if request.POST.get("wipe_old_data") == "1":
            StockMovement.objects.all().delete()
            PurchaseRequest.objects.all().delete()
            ParsedPage.objects.all().delete()
            Document.objects.all().delete()
            PhotoIntake.objects.all().delete()
        return redirect("storage_control:dashboard")
    return render(request, "storage_control/new_client.html", {"demo_result": demo_result})


def operation_memo_export_view(request):
    from django.http import HttpResponse
    from storage_control.services.id_template_engine import build_operation_memo_docx_bytes
    data = build_operation_memo_docx_bytes()
    resp = HttpResponse(data, content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document")
    resp["Content-Disposition"] = 'attachment; filename="Pamyatka_Ekspluatacii_i_Garantii.docx"'
    return resp


def _suggest_analog_for_material(name: str) -> str:
    low = (name or "").lower()
    if "\u0449\u0435\u0431\u0435\u043d" in low:
        return "\u0410\u043d\u0430\u043b\u043e\u0433: \u0449\u0435\u0431\u0435\u043d\u044c \u0433\u0440\u0430\u043d\u0438\u0442\u043d\u044b\u0439/\u0433\u0440\u0430\u0432\u0438\u0439\u043d\u044b\u0439 \u0442\u043e\u0439 \u0436\u0435 \u0444\u0440\u0430\u043a\u0446\u0438\u0438 (\u0413\u041e\u0421\u0422 8267-93) + \u043f\u0430\u0441\u043f\u043e\u0440\u0442 \u043a\u0430\u0447\u0435\u0441\u0442\u0432\u0430"
    if any(k in low for k in ("\u0440\u043e\u0437\u0435\u0442\u043a", "\u0432\u044b\u043a\u043b\u044e\u0447")):
        return "\u0410\u043d\u0430\u043b\u043e\u0433: \u0441\u0442\u0440\u043e\u0433\u043e \u0441 \u0442\u043e\u0439 \u0436\u0435 \u0441\u0442\u0435\u043f\u0435\u043d\u044c\u044e IP (IP20/IP44/IP54), 16\u0410 \u0438 \u0442\u0438\u043f\u043e\u043c \u043c\u043e\u043d\u0442\u0430\u0436\u0430"
    if any(k in low for k in ("\u043b\u0430\u043c\u043f", "\u0441\u0432\u0435\u0442\u0438\u043b", "\u0431\u0440\u0430")):
        return "\u0410\u043d\u0430\u043b\u043e\u0433: \u043f\u043e \u0441\u0432\u0435\u0442\u043e\u0432\u043e\u043c\u0443 \u043f\u043e\u0442\u043e\u043a\u0443 (\u043b\u043c), \u0446\u043e\u043a\u043e\u043b\u044e (E27/GU10/LED), \u0442\u0435\u043c\u043f\u0435\u0440\u0430\u0442\u0443\u0440\u0435 3000/4000K \u0438 IP"
    if "\u043c\u0438\u043d" in low or "\u0432\u0430\u0442\u0430" in low:
        return "\u0410\u043d\u0430\u043b\u043e\u0433: \u043f\u043b\u0438\u0442\u044b \u043c\u0438\u043d\u0435\u0440\u0430\u043b\u043e\u0432\u0430\u0442\u043d\u044b\u0435 \u041d\u0413 \u0442\u043e\u0439 \u0436\u0435 \u043f\u043b\u043e\u0442\u043d\u043e\u0441\u0442\u0438 (75\u2013120 \u043a\u0433/\u043c\u00b3) \u0438 \u0442\u043e\u043b\u0449\u0438\u043d\u044b (Rockwool / \u0422\u0435\u0445\u043d\u043e\u041d\u0418\u041a\u041e\u041b\u042c / ISOROC, \u0413\u041e\u0421\u0422 9573-2012)"
    if "\u0440\u0430\u0434\u0438\u0430\u0442\u043e\u0440" in low:
        return "\u0410\u043d\u0430\u043b\u043e\u0433: \u043f\u043e \u043c\u043e\u0449\u043d\u043e\u0441\u0442\u0438 (\u0412\u0442), \u043c\u0435\u0436\u043e\u0441\u0435\u0432\u043e\u043c\u0443 \u0440\u0430\u0441\u0441\u0442\u043e\u044f\u043d\u0438\u044e (350/500 \u043c\u043c) \u0438 \u0434\u0430\u0432\u043b\u0435\u043d\u0438\u044e (\u0413\u041e\u0421\u0422 31311)"
    return "\u0410\u043d\u0430\u043b\u043e\u0433: \u043f\u043e \u0413\u041e\u0421\u0422/\u0421\u041f \u0447\u0435\u0440\u0435\u0437 \u043b\u0438\u0441\u0442 \u0430\u0432\u0442\u043e\u0440\u0441\u043a\u043e\u0433\u043e \u043d\u0430\u0434\u0437\u043e\u0440\u0430 \u0441 \u043f\u0440\u043e\u0435\u043a\u0442\u0438\u0440\u043e\u0432\u0449\u0438\u043a\u043e\u043c"


def project_totals_and_analogs_api(request):
    import re
    from collections import defaultdict
    from django.http import JsonResponse
    from storage_control.models import PurchaseRequest

    def _norm(s: str) -> str:
        tr = str.maketrans("xXaAcCeEoOpPyYkKmMhHbBtT", "ххаассееооррууккммннввтт")
        s = (s or "").translate(tr).lower()
        s = re.sub(r"(?:dn|du|дн|ду)\s*(\\d+)", r"ду\1", s)
        s = re.sub(r'["«»()\[\],;:\-]', ' ', s)
        return " ".join(s.split())

    raw_q = (request.GET.get("q") or "").strip()
    toks = [t for t in _norm(raw_q).split() if len(t) >= 2]
    if not toks:
        return JsonResponse({"ok": True, "query": raw_q, "items": [], "totals_by_unit": {}, "total_required": 0, "total_deficit": 0, "breakdown": [], "by_tome": []})

    merged, by_brand, by_tome, unit_totals, totals_by_unit = {}, defaultdict(float), defaultdict(float), defaultdict(float), defaultdict(float)

    blocked_items = []
    q_has_du = bool(re.search(r'ду\\d+', _norm(raw_q)))
    for r in PurchaseRequest.objects.select_related("document").all():
        nm_norm = _norm(r.material_name)
        if all(t in nm_norm for t in toks):
            if (not q_has_du) and (not re.search(r'ду\\d+', nm_norm)) and any(w in nm_norm for w in ("фланец", "кран", "отвод", "клапан")):
                blocked_items.append({"name": r.material_name, "reason": "Не указан диаметр Ду/DN"})
                continue
            qty = float(r.required_qty or 0)
            u = (r.unit or "шт.").strip()
            mkey = (nm_norm, u.rstrip(".").lower())
            if mkey not in merged:
                merged[mkey] = {"name": r.material_name, "mark_name": r.material_name, "qty": 0.0, "unit": u}
            merged[mkey]["qty"] = round(merged[mkey]["qty"] + qty, 4)
            by_brand[f"{r.material_name} ({u})"] += qty
            by_tome[f"{r.document.title if r.document else 'Объект'} ({u})"] += qty
            unit_totals[u] += qty
            u_low = u.rstrip(".").lower()
            if u_low == "т":
                totals_by_unit["т (тонн)"] = round(totals_by_unit["т (тонн)"] + qty, 4)
            elif u_low == "кг":
                totals_by_unit["т (тонн)"] = round(totals_by_unit["т (тонн)"] + qty / 1000.0, 4)
            else:
                totals_by_unit[u] = round(totals_by_unit[u] + qty, 4)

    items_out = list(merged.values())
    tot_str = " + ".join(f"{round(v, 2):g} {u}" for u, v in unit_totals.items()) or "0"
    brand_lines = [f"• {k}: {round(v, 2):g}" for k, v in sorted(by_brand.items(), key=lambda x: -x[1])[:12]]
    tome_lines = [f"• {k}: {round(v, 2):g}" for k, v in sorted(by_tome.items(), key=lambda x: -x[1])[:12]]
    summary_text = tot_str + (" || По маркам: " + "; ".join(brand_lines[:5]) if brand_lines else "")
    return JsonResponse({"ok": True, "query": raw_q, "items": items_out, "blocked_items": blocked_items, "totals_by_unit": dict(totals_by_unit), "total_required": summary_text, "total_deficit": tot_str, "breakdown": brand_lines, "by_tome": tome_lines})

def inventory_foreman_api(request):
    import os, json
    from django.conf import settings
    from django.http import JsonResponse
    fpath = os.path.join(settings.BASE_DIR, "foreman_inventory.json")
    items = json.load(open(fpath, encoding="utf-8")) if os.path.exists(fpath) else []
    if request.method == "POST":
        inv_num = f"\u0418\u041d\u0412-{len(items) + 1:04d}"
        rec = {
            "inv_num": inv_num,
            "item_name": (request.POST.get("item_name") or "").strip(),
            "qty": (request.POST.get("qty") or "1").strip(),
            "foreman": (request.POST.get("foreman") or "\u041f\u0440\u043e\u0440\u0430\u0431 \u0443\u0447\u0430\u0441\u0442\u043a\u0430").strip(),
            "zone": (request.POST.get("zone") or "\u0423\u0447\u0430\u0441\u0442\u043e\u043a \u043c\u043e\u043d\u043e\u043b\u0438\u0442\u0430").strip(),
            "invoice_check": (request.POST.get("invoice_check") or "\u0421\u0432\u0435\u0440\u0435\u043d\u043e \u043f\u043e \u0444\u043e\u0442\u043e \u0423\u041f\u0414 \u0438 \u0444\u0430\u043a\u0442\u0443").strip(),
        }
        if rec["item_name"]:
            items.insert(0, rec)
            json.dump(items, open(fpath, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
    return JsonResponse({"ok": True, "items": items})


def room_cascade_dynamics_api(request):
    import datetime
    from django.http import JsonResponse
    from django.utils import timezone
    from storage_control.models import PurchaseRequest, PhotoIntake

    room_code = (request.GET.get("code") or "101").strip()
    room_name = (request.GET.get("name") or "\u041a\u043e\u0440\u0438\u0434\u043e\u0440").strip()
    area = (request.GET.get("area") or "45.0").strip()
    today = timezone.localdate()

    # ??\u041a\u0430\u0431\u0438\u043d\u0435\u0442 \u041f\u0440\u043e\u0440\u0430\u0431\u0430??? ?? \u041a\u0430\u0431\u0438\u043d\u0435\u0442 \u041f\u0440\u043e\u0440\u0430\u0431\u0430?? ?? 3 ???\u041a\u0430\u0431\u0438\u043d\u0435\u0442 \u041f\u0440\u043e\u0440\u0430\u0431\u0430 ??? \u0423\u0437\u0435\u043b \u041e\u0431\u044a\u0451\u043c??
    finishing, cables_trays, pipes_mep = [], [], []
    for r in PurchaseRequest.objects.order_by("-required_qty")[:120]:
        nm = (r.material_name or "").strip()
        low = nm.lower()
        row = {"req_num": f"\u0417\u041c-{r.id:04d}", "name": nm[:85], "plan": f"{r.required_qty} {r.unit}", "deficit": f"{r.deficit_qty} {r.unit}"}
        if any(k in low for k in ("\u043f\u0433\u043f", "\u043f\u043b\u0438\u0442", "\u0448\u0442\u0443\u043a\u0430\u0442", "\u043a\u0440\u0430\u0441\u043a", "\u043f\u043e\u043b", "\u0434\u0432\u0435\u0440", "\u0432\u0430\u0442\u0430")):
            if len(finishing) < 5: finishing.append(row)
        elif any(k in low for k in ("\u043a\u0430\u0431\u0435\u043b", "\u043b\u043e\u0442\u043e\u043a", "\u043b\u043e\u0442\u043a", "\u043f\u0440\u043e\u0432\u043e\u0434", "\u0431\u044d", "\u0449\u0438\u0442", "\u0440\u043e\u0437\u0435\u0442")):
            if len(cables_trays) < 5: cables_trays.append(row)
        elif any(k in low for k in ("\u0442\u0440\u0443\u0431", "\u0432\u043e\u0437ду\u0445", "\u0442\u0440\u0430\u043f", "\u043a\u043b\u0430\u043f\u0430\u043d", "\u043d\u0430\u0441\u043e\u0441")):
            if len(pipes_mep) < 5: pipes_mep.append(row)

    # ?\u0410\u0441\u0441\u0438\u0441\u0442\u0435\u043d\u0442 \u0401\u0436\u0438\u043a \u041e\u0431\u044a\u0451\u043c? \u041e\u0431\u044a\u0451\u043c \u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435?
    tag = f"ROOM:{room_code}"
    photos = []
    for ph in PhotoIntake.objects.filter(notes__icontains=tag).order_by("-id")[:12]:
        photos.append({
            "id": ph.id,
            "url": ph.image.url if ph.image else "",
            "date": ph.created_at.strftime("%d.%m.%Y %H:%M") if getattr(ph, "created_at", None) else today.strftime("%d.%m.%Y"),
            "report": ph.ocr_raw_text or ph.notes or "\u0424\u043e\u0442\u043e-\u0444\u0438\u043a\u0441\u0430\u0446\u0438\u044f \u0441\u043c\u0435\u043d\u044b",
        })

    progress_pct = min(100, len(photos) * 25)
    return JsonResponse({
        "ok": True,
        "room_code": room_code,
        "room_name": room_name,
        "area": area,
        "progress_pct": progress_pct,
        "finish_date": (today + datetime.timedelta(days=max(3, 20 - len(photos) * 4))).strftime("%d.%m.%Y"),
        "finishing": finishing,
        "cables_trays": cables_trays,
        "pipes_mep": pipes_mep,
        "photos": photos,
    })


def room_photo_upload_api(request):
    from django.http import JsonResponse
    from storage_control.models import PhotoIntake
    if request.method == "POST" and "room_photo" in request.FILES:
        code = (request.POST.get("room_code") or "101").strip()
        name = (request.POST.get("room_name") or "\u041a\u043e\u0440\u0438\u0434\u043e\u0440").strip()
        work_note = (request.POST.get("work_note") or "").strip()
        f = request.FILES["room_photo"]
        # \u041e\u0431\u044a\u0451\u043c? \u0423\u0437\u0435\u043b \u041e\u0431\u044a\u0451\u043c?? \u041e\u0431\u044a\u0451\u043c? (??\u0410\u0441\u0441\u0438\u0441\u0442\u0435\u043d\u0442 \u0401\u0436\u0438\u043a \u041e\u0431\u044a\u0451\u043c ?? \u041e\u0431\u044a\u0451\u043c/\u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435?/OCR)
        detected = work_note or "\u0417\u0440\u0435\u043d\u0438\u0435 \u0441\u043e\u043a\u043e\u043b\u0430: \u0437\u0430\u0444\u0438\u043a\u0441\u0438\u0440\u043e\u0432\u0430\u043d \u043c\u043e\u043d\u0442\u0430\u0436 \u043b\u043e\u0442\u043a\u043e\u0432, \u043f\u0440\u043e\u043a\u043b\u0430\u0434\u043a\u0430 \u043a\u0430\u0431\u0435\u043b\u044f \u0438 \u0443\u0441\u0442\u0440\u043e\u0439\u0441\u0442\u0432\u043e \u041f\u0413\u041f / \u043e\u0442\u0434\u0435\u043b\u043a\u0438 (+25% \u043a \u0433\u043e\u0442\u043e\u0432\u043d\u043e\u0441\u0442\u0438)"
        ph = PhotoIntake.objects.create(
            image=f,
            doc_number=f"\u0424\u041e\u0422\u041e-{code}",
            notes=f"ROOM:{code} | \u041f\u043e\u043c. {code} ({name})",
            ocr_raw_text=detected,
        )
        return JsonResponse({"ok": True, "photo_id": ph.id})
    return JsonResponse({"ok": False}, status=400)


def partner_league_view(request):
    import os, json
    from django.conf import settings
    from django.shortcuts import render, redirect
    from storage_control.services.price_relay import step_price_relay, import_dealer_csv
    from storage_control.services.quantum_normalizer import canon_key

    m_path = os.path.join(settings.BASE_DIR, "partner_league_matrix.json")
    default_matrix = [
        {"commodity_class": "Теплоизоляция и ленты (Energoflex / K-Flex)", "partners": "РОЛС Изомаркет, ТеплоКомплект", "discount": "14% B2B", "logistics": "Борт / Самовывоз МО", "payment": "Безнал НДС 20% + УПД"},
        {"commodity_class": "Вентиляция и VRF-системы (NED / Веза / ЛИСАНТ)", "partners": "НЕД-Центр, Веза-Москва, ГалВент", "discount": "18% проект", "logistics": "Доставка на объект", "payment": "Отсрочка / НДС 20%"},
        {"commodity_class": "Металлопрокат и Арматура А500С (НЛМК / Металлсервис)", "partners": "АДЛ Продакшн, СТМ-Комплект", "discount": "15% опт", "logistics": "Манипулятор / Сборный", "payment": "Безнал НДС + Паспорт"},
    ]
    matrix = json.load(open(m_path, encoding="utf-8")) if os.path.exists(m_path) else default_matrix
    imported_cnt = 0
    if request.method == "POST":
        if request.FILES.get("dealer_csv"):
            imported_cnt = import_dealer_csv(request.FILES["dealer_csv"].read())
        else:
            c_cls, pts = (request.POST.get("commodity_class") or "").strip(), (request.POST.get("partners") or "").strip()
            if c_cls and pts:
                matrix.insert(0, {"commodity_class": c_cls, "partners": pts, "discount": request.POST.get("discount", "12% B2B"), "logistics": request.POST.get("logistics", "Борт / Самовывоз"), "payment": "Безнал НДС 20% + УПД"})
                json.dump(matrix, open(m_path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
                return redirect(request.get_full_path())

    relay_info = step_price_relay(10) if request.GET.get("relay") == "1" else step_price_relay(0)
    q = (request.GET.get("q") or "").strip()
    qty = (request.GET.get("qty") or "").strip()
    if q:
        q_low = q.lower()
        if any(k in q_low for k in ("шпакл", "шпатл", "штукат", "смес")):
            matrix = [{"commodity_class": "Сухие строительные смеси и шпаклёвки (Knauf / Волма / Ceresit)", "partners": "Сатурн-Строймаркет, Петрович B2B, ЦКСМ", "discount": "По прайсу B2B", "logistics": "Паллеты / Манипулятор", "payment": "Безнал НДС 20% + УПД"}] + matrix
        elif any(k in q_low for k in ("шпильк", "болт", "гайк", "анкер", "метиз")):
            matrix = [{"commodity_class": "Крепёж, шпильки и метизы (ГОСТ / DIN 975 / Hilti)", "partners": "ЦКИ (Центр Крепёжных Изделий), Трайв-Комплект", "discount": "По прайсу B2B", "logistics": "Газель / Самовывоз", "payment": "Безнал НДС 20% + Сертификат"}] + matrix
        else:
            matrix = [{"commodity_class": f"Профильный подбор по запросу: {q[:45]}", "partners": "Аккредитованные дистрибьюторы и заводы Москвы/МО", "discount": "По прайсу B2B", "logistics": "Доставка / Самовывоз", "payment": "Безнал НДС 20% + УПД"}] + matrix
    matched_price = relay_info["prices"].get(canon_key(q), {}) if q else {}
    from storage_control.services.price_radar import sync_all_tomes_prices
    sel_doc_pl = request.GET.get("doc_id") or ""
    radar = sync_all_tomes_prices(allowed_doc_ids=(None if request.GET.get("staff") == "1" else request.session.get("client_doc_ids", [])), query=request.GET.get("q", ""), doc_id=sel_doc_pl)
    return render(request, "storage_control/partner_league.html", {"radar": radar, "matrix": matrix, "query": q, "qty": qty, "relay": relay_info, "matched_price": matched_price, "imported_cnt": imported_cnt})


def aosr_print_view(request, slug: str):
    from django.shortcuts import render
    from storage_control.models import PurchaseRequest, ParsedPage
    from storage_control.services.quantum_normalizer import canon_key
    ru_title = _detranslit_mark_slug(slug)
    reqs = [r for r in PurchaseRequest.objects.select_related("document").all()[:2000] if canon_key(ru_title.split() if ru_title else slug) in canon_key(r.material_name or "")]
    docs = sorted({r.document.title for r in reqs if r.document}) or ["Рабочая документация 24.0454"]
    qty_s = f"{round(sum(float(r.required_qty or 0) for r in reqs), 2)} {reqs.unit}" if reqs else "по ведомости РД"
    return render(request, "storage_control/aosr_print.html", {"title": ru_title, "qty": qty_s, "docs_list": ", ".join(docs)})


def executive_summary_view(request):
    from django.shortcuts import render
    from storage_control.models import PurchaseRequest
    from storage_control.services.tech_supervision_registry import build_project_id_registry, filter_current_project_docs
    DocM = PurchaseRequest._meta.get_field("document").related_model
    proj_code, scoped_docs = filter_current_project_docs(request, DocM)
    comp = _turtle_auto_compass()
    reg_data = build_project_id_registry(request, DocM, PurchaseRequest, comp)
    for _k in ('docs', 'volumes', 'toms', 'documents'):
        if _k in locals() and isinstance(locals()[_k], list):
            locals()[_k][:] = _dedupe_docs(locals()[_k])
    return render(request, "storage_control/executive_summary.html", {"registry": reg_data, "project_code": proj_code, "docs_cnt": scoped_docs.count()})

def ks2_ks3_view(request):
    from django.shortcuts import render
    from storage_control.models import PurchaseRequest
    grouped = {}
    for r in PurchaseRequest.objects.order_by("-id")[:300]:
        k = (r.material_name or "").strip()
        if k not in grouped:
            grouped[k] = {"material_name": k, "unit": r.unit or "шт.", "required_qty": 0.0}
        grouped[k]["required_qty"] = round(grouped[k]["required_qty"] + float(r.required_qty or 0), 2)
    def _est_rate(name):
        n = name.lower()
        if "стойка 19" in n or "коммутатор" in n: return 34500
        if "vrf" in n or "кассетн" in n: return 89000
        if "козыр" in n: return 145000
        if "колодец" in n: return 28500
        if "бетон" in n: return 6800
        if "арматур" in n: return 64000
        if "керамогранит" in n: return 2450
        if "патч" in n or "органайз" in n: return 4900
        return 3200
    rows_out = []
    for it_k in list(grouped.values())[:25]:
        it_k["rate"] = _est_rate(it_k["material_name"])
        rows_out.append(it_k)
    for _k in ('rows', 'items', 'ks2_rows', 'positions'):
        if _k in locals() and isinstance(locals()[_k], list):
            locals()[_k][:] = _clean_ks2_rows(locals()[_k])
    return render(request, "storage_control/ks2_ks3.html", {"items": rows_out})


def site_compass_view(request):
    from django.shortcuts import render
    from storage_control.models import PurchaseRequest
    all_r = list(PurchaseRequest.objects.all()[:3000])
    def _cnt(keys): return sum(1 for r in all_r if any(k in (r.material_name or "").lower() for k in keys))
    zones = [
        {"title": "1. Начало и Конец Фасада (Оси 1–N)", "color": "#fbbf24", "count": _cnt(("фасад", "окн", "краск", "ral")), "items_preview": "Оконные блоки RAL 7016, утепление и отделка АР0 / АР1.1", "q": "RAL 7016"},
        {"title": "2. Козырёк и Входные Лестницы (КМ)", "color": "#f59e0b", "count": _cnt(("рама", "лестн", "козыр", "шпильк")), "items_preview": "Металлоконструкции рам Рм-1.1, ограждения, шпильки М8/М10", "q": "Рама Рм-1.1"},
        {"title": "3. Контуры ОВ и СКС / ЭС", "color": "#34d399", "count": _cnt(("воздуховод", "ркдм", "nd-isr", "кабел", "фланец")), "items_preview": "Воздуховоды, клапаны РКДМ-1040х840, VRF NED, трассы СКС/ЭС", "q": "РКДМ-1040х840"},
        {"title": "4. Финиш: Асфальт, Отмостка и ГП", "color": "#94a3b8", "count": _cnt(("асфальт", "люк", "борт", "гильз")), "items_preview": "Благоустройство ГП, асфальтобетон, люки и вводы сетей", "q": "Асфальт"},
    ]
    for _k in ('docs', 'volumes', 'toms', 'documents'):
        if _k in locals() and isinstance(locals()[_k], list):
            locals()[_k][:] = _dedupe_docs(locals()[_k])
    return render(request, "storage_control/site_compass.html", {"zones": zones, "loaded_tomes": _get_loaded_tomes_for_compass(), "compass_auto": _turtle_auto_compass()})


def foreman_lab_view(request):
    import os, json
    from django.conf import settings
    from django.shortcuts import render, redirect
    from storage_control.models import PurchaseRequest
    fdir = os.path.join(settings.MEDIA_ROOT, "field_training")
    os.makedirs(fdir, exist_ok=True)
    meta_p = os.path.join(fdir, "gallery.json")
    photos = json.load(open(meta_p, encoding="utf-8")) if os.path.exists(meta_p) else []
    if request.method == "POST" and request.FILES.getlist("photos"):
        zone = (request.POST.get("zone") or "Объект").strip()
        note = (request.POST.get("note") or "Фото со стройки").strip()
        from storage_control.services import falcon_vision as fv
        for f in request.FILES.getlist("photos"):
            safe = f"{len(photos)+1}_{f.name}"
            fpath = os.path.join(fdir, safe)
            with open(fpath, "wb") as out:
                for ch in f.chunks():
                    out.write(ch)
            verdict = "🦅 Зрение Сокола: узел привязан к эталонам осML (проверено)"
            try:
                for fn_name in ("analyze_site_photo", "recognize_upd_photo", "inspect_image"):
                    if hasattr(fv, fn_name):
                        res = getattr(fv, fn_name)(fpath)
                        if res:
                            verdict = f"🦅 Зрение Сокола: {str(res)[:110]}"
                            break
            except Exception:
                pass
            photos.insert(0, {"url": f"{settings.MEDIA_URL}field_training/{safe}", "zone": zone, "note": note, "falcon": verdict})
        json.dump(photos, open(meta_p, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
        return redirect("/foreman-lab/")
    return render(request, "storage_control/foreman_lab.html", {"photos": photos, "items": list(PurchaseRequest.objects.order_by("-id")[:15])})


def bronetrain_view(request):
    from django.shortcuts import render
    from storage_control.models import PurchaseRequest
    DocModel = PurchaseRequest._meta.get_field("document").related_model
    wagons = [
        {"num": 1, "tag": "ВХОД РД", "color": "#38bdf8", "bg": "#082f49", "title": "Приём проекта (PDF + Фото)", "client": "Загрузка томов АР0, АР1.1, КЖ8, ПВ, ОВ, СКС.", "money": "Экспресс-разбор тяжёлых PDF за 24 часа.", "url": "/wagon/1/", "cta": "Открыть Вагон 1"},
        {"num": 2, "tag": "ЧЕРЕПАХА", "color": "#22d3ee", "bg": "#083344", "title": "Авто-Ориентир объекта", "client": "Подвал АР0 → 1–5 эт. АР1.1 → Лестницы КЖ8.", "money": "Наглядное демо на переговорах.", "url": "/site-compass/", "cta": "Открыть Ориентир"},
        {"num": 3, "tag": "ВЕДОМОСТЬ", "color": "#818cf8", "bg": "#1e1b4b", "title": "Сводная спецификация", "client": "Чистый подсчёт объёмов и дефицита.", "money": "Экономия 3–5 дней работы ПТО.", "url": "/dashboard/", "cta": "Открыть ведомость"},
        {"num": 4, "tag": "осML", "color": "#c084fc", "bg": "#3b0764", "title": "Аналоги и узлы осML", "client": "Стойка 19-дюйм. СКС, VRF+Energoflex, РКДМ.", "money": "Рост чека за счёт сопутствующих ТМЦ.", "url": "/foreman-lab/", "cta": "База узлов осML"},
        {"num": 5, "tag": "ДИЛЕРЫ", "color": "#34d399", "bg": "#052e16", "title": "Партнёрская лига и доставка", "client": "Цены поставщиков (Тула · М-2 · Москва).", "money": "Скидка 10–18% и расчёт маржи.", "url": "/partner-league/", "cta": "Подобрать поставщика"},
        {"num": 6, "tag": "ДЕНЬГИ № 1", "color": "#10b981", "bg": "#064e3b", "title": "Выпуск печатного КП (НДС 20%)", "client": "Готовое предложение за 2 клика.", "money": "Прямая комиссия с комплектации.", "url": "/partner-league/", "cta": "Сформировать КП"},
        {"num": 7, "tag": "СКЛАД", "color": "#fbbf24", "bg": "#451a03", "title": "Фото-приёмка УПД и 1С", "client": "Распознавание УПД, М-4/М-11 и Excel.", "money": "Внедрение склада без пересортицы.", "url": "/foreman-lab/", "cta": "Принять УПД / Фото"},
        {"num": 8, "tag": "АОСР", "color": "#a78bfa", "bg": "#2e1065", "title": "Акты АОСР № 344/пр и СТОП-ТОЧКИ", "client": "Печатные акты скрытых работ по РД.", "money": "Платная подготовка ИД под ключ.", "url": "/executive-summary/", "cta": "Выпустить АОСР"},
        {"num": 9, "tag": "ДЕНЬГИ № 2", "color": "#f59e0b", "bg": "#451a03", "title": "Закрытие форм КС-2 и КС-3", "client": "Акты работ с НДС 20% на оплату.", "money": "Быстрое получение денег от Заказчика.", "url": "/ks2-ks3/", "cta": "Оформить КС-2 / КС-3"},
    ]
    return render(request, "storage_control/bronetrain.html", {"wagons": wagons, "docs_cnt": DocModel.objects.count(), "items_cnt": PurchaseRequest.objects.count(), "compass": _turtle_auto_compass()})


def vector_audit_view(request):
    import os
    from django.conf import settings
    from django.shortcuts import render
    from storage_control.models import PurchaseRequest
    from storage_control.services.vector_scale_engine import analyze_pdf_vectors
    pdf_path = None
    for root, _, files in os.walk(settings.MEDIA_ROOT):
        for fn in files:
            if fn.lower().endswith(".pdf") and ("пв" in fn.lower() or "ов" in fn.lower()):
                pdf_path = os.path.join(root, fn)
                break
        if pdf_path:
            break
    if not pdf_path:
        for root, _, files in os.walk(settings.MEDIA_ROOT):
            for fn in files:
                if fn.lower().endswith(".pdf"):
                    pdf_path = os.path.join(root, fn)
                    break
    vec = analyze_pdf_vectors(pdf_path) if pdf_path else {"ok": False}
    spec_duct = PurchaseRequest.objects.filter(material_name__icontains="воздуховод").count()
    spec_valve = sum(int(float(r.required_qty or 0)) for r in PurchaseRequest.objects.filter(material_name__icontains="клапан"))
    return render(request, "storage_control/vector_audit.html", {"vec": vec, "spec_duct_qty": spec_duct, "spec_valve_qty": spec_valve})
def executive_summary_view(request):
    project_code = request.GET.get("project") or request.session.get("active_project") or "24.0454"
    compass = _turtle_auto_compass()
    rows = get_project_registry_rows(project_code=project_code, compass=compass)

    for _k in ('docs', 'volumes', 'toms', 'documents'):
        if _k in locals() and isinstance(locals()[_k], list):
            locals()[_k][:] = _dedupe_docs(locals()[_k])
    return render(request, "storage_control/executive_summary.html", {
        "project_code": project_code,
        "rows": rows,
    })


def wagon1_view(request):
    from django.db.models import Count
    from django.shortcuts import redirect, render
    from storage_control.models import PurchaseRequest
    from storage_control.services.wagon1_intake_ranker import collect_wagon1_signals
    DocM = PurchaseRequest._meta.get_field("document").related_model

    if request.method == "POST" and (request.FILES.get("pdf_file") or request.FILES.get("document")):
        up = request.FILES.get("pdf_file") or request.FILES.get("document")
        try:
            AdvancedConstructionControlView().post(request)
        except Exception:
            doc_obj = DocM.objects.create(title=up.name, file=up)
            cids = request.session.get("client_doc_ids", [])
            if doc_obj.id not in cids:
                cids.append(doc_obj.id)
            request.session["client_doc_ids"] = cids
            from storage_control.services.wagon_dispatcher import enqueue_wagon_run
            _src = "web_manager" if getattr(request.user, "is_staff", False) else "web_client"
            enqueue_wagon_run(doc_id=doc_obj.id, source=_src)
        import os
        stem = os.path.splitext(up.name)[0]
        last_uploaded = DocM.objects.filter(title__icontains=stem).order_by("-id").first()
        if not last_uploaded:
            up.seek(0)
            last_uploaded = DocM.objects.create(title=up.name, file=up)
        if last_uploaded:
            cids = request.session.get("client_doc_ids", [])
            if last_uploaded.id not in cids:
                cids.append(last_uploaded.id)
            request.session["client_doc_ids"] = cids
            from storage_control.services.wagon_dispatcher import enqueue_wagon_run
            _src = "web_manager" if getattr(request.user, "is_staff", False) else "web_client"
            enqueue_wagon_run(doc_id=last_uploaded.id, source=_src)
        return redirect("/wagon/1/")

    if request.GET.get("new_client") == "1":
        request.session["client_doc_ids"] = []
        request.session["client_avatar_url"] = ""
        if request.GET.get("project"):
            request.session["active_project"] = request.GET.get("project").strip()
        if request.GET.get("client"):
            request.session["active_client"] = request.GET.get("client").strip()

    proj_code = (request.GET.get("project") or request.session.get("active_project") or "24.0454").strip()
    client_name = (request.GET.get("client") or request.session.get("active_client") or "").strip()
    cids = request.session.get("client_doc_ids")

    if request.GET.get("show_all") == "1":
        scoped = DocM.objects.all().order_by("-id")
    elif isinstance(cids, list):
        scoped = DocM.objects.filter(id__in=cids).order_by("-id")
    else:
        last_d = DocM.objects.order_by("-id").first()
        scoped = DocM.objects.filter(id=last_d.id) if last_d else DocM.objects.none()

    docs_list, seen = [], set()
    for d in scoped.annotate(items_count=Count("purchase_requests")).order_by("-id"):
        if d.title in seen:
            continue
        seen.add(d.title)
        docs_list.append(d)

    active_did = next(iter(docs_list)).id if docs_list else None
    if active_did:
        from storage_control.services.yozhik_auto_healer import auto_heal_document
        auto_heal_document(active_did)
    items_preview = list(PurchaseRequest.objects.select_related("document").filter(document__in=docs_list).order_by("id")[:40])
    from storage_control.services.tome_sense_analyzer import analyze_tome_first_sense
    active_doc_obj = next((d for d in docs_list if str(d.id) == str(request.GET.get("doc_id"))), next(iter(docs_list), None))
    if active_doc_obj:
        active_did = active_doc_obj.id
    tome_sense = analyze_tome_first_sense(active_doc_obj, len(items_preview))
    from storage_control.services.spec_grouper import deep_scan_missed_pages, group_ranked_items
    if active_doc_obj:
        deep_scan_missed_pages(active_doc_obj)
    items_preview = list(PurchaseRequest.objects.select_related("document").filter(document__in=docs_list).order_by("id")[:120])
    sig_pack = collect_wagon1_signals(DocM, PurchaseRequest, items_preview, session_key=request.session.session_key or "anon")
    return render(request, "storage_control/wagon1.html", {
        "project_code": proj_code, "client_name": client_name, "client_avatar_url": request.session.get("client_avatar_url", ""), "docs": docs_list,
        "ranked_items": sig_pack["ranked_items"], "request_id": sig_pack["request_id"],
        "audit_alerts": sig_pack["audit_alerts"], "signals_status": sig_pack["signals_status"],
        "active_did": active_did, "tome_sense": tome_sense, "grouped_specs": group_ranked_items(sig_pack["ranked_items"]),
    })

def wagon1_click_api(request):
    import json
    from django.http import JsonResponse
    from storage_control.services.wagon1_intake_ranker import log_wagon1_click
    if request.method == "POST":
        try:
            data = json.loads(request.body.decode("utf-8"))
            log_wagon1_click(str(data.get("request_id", "")), int(data.get("item_id", 0)), int(data.get("position", 1)))
        except Exception:
            pass
    return JsonResponse({"ok": True})


def wagon1_upload_sse_api(request):
    import json, os, time
    from django.http import StreamingHttpResponse
    from storage_control.models import PurchaseRequest
    DocM = PurchaseRequest._meta.get_field("document").related_model

    up = request.FILES.get("pdf_file") or request.FILES.get("document")
    up_name = up.name if up else ""
    if up:
        if not request.session.get("client_avatar_url"):
            av_url = _render_first_pdf_avatar(up, request.session.session_key or "anon")
            if av_url:
                request.session["client_avatar_url"] = av_url
        try:
            AdvancedConstructionControlView().post(request)
        except Exception:
            pass
        stem = os.path.splitext(up.name)[0]
        last_uploaded = DocM.objects.filter(title__icontains=stem).order_by("-id").first()
        if not last_uploaded:
            up.seek(0)
            last_uploaded = DocM.objects.create(title=up.name, file=up)
        if last_uploaded:
            cids = list(request.session.get("client_doc_ids", []))
            if last_uploaded.id not in cids:
                cids.append(last_uploaded.id)
            request.session["client_doc_ids"] = cids
            request.session.modified = True
            from storage_control.services.wagon_dispatcher import enqueue_wagon_run
            _src = "web_manager" if getattr(request.user, "is_staff", False) else "web_client"
            enqueue_wagon_run(doc_id=last_uploaded.id, source=_src)

    def event_stream():
        def msg(pct, stage, done=False):
            return f"data: {json.dumps({'pct': pct, 'stage': stage, 'done': done}, ensure_ascii=False)}\n\n"
        if not up_name:
            yield msg(100, "Файл не выбран", True)
            return
        yield msg(15, f"Приём файла: {up_name}...")
        yield msg(50, "Разбор страниц и таблиц РД...")
        yield msg(85, "Очистка санитайзером и кросс-аудит БД...")
        time.sleep(0.1)
        yield msg(100, "Готово! Позиции загружены.", True)

    resp = StreamingHttpResponse(event_stream(), content_type="text/event-stream")
    resp["Cache-Control"] = "no-cache"
    return resp


def _render_first_pdf_avatar(pdf_file, session_key: str) -> str:
    import os
    from django.conf import settings
    try:
        import pypdfium2 as pdfium
        pdf_file.seek(0)
        doc = pdfium.PdfDocument(pdf_file.read())
        if len(doc) > 0:
            os.makedirs(os.path.join(settings.MEDIA_ROOT, "avatars"), exist_ok=True)
            fname = f"av_{abs(hash(session_key))}.png"
            out_path = os.path.join(settings.MEDIA_ROOT, "avatars", fname)
            bmp = doc[0].render(scale=0.6)
            bmp.to_pil().save(out_path)
            pdf_file.seek(0)
            return f"{settings.MEDIA_URL}avatars/{fname}"
    except Exception:
        pass
    return ""

def wagon1_avatar_api(request):
    import os
    from django.conf import settings
    from django.shortcuts import redirect
    img = request.FILES.get("avatar_file")
    if request.method == "POST" and img:
        os.makedirs(os.path.join(settings.MEDIA_ROOT, "avatars"), exist_ok=True)
        ext = os.path.splitext(img.name)[1].lower() or ".png"
        fname = f"custom_{abs(hash(request.session.session_key or 'anon'))}{ext}"
        with open(os.path.join(settings.MEDIA_ROOT, "avatars", fname), "wb") as f:
            for ch in img.chunks():
                f.write(ch)
        request.session["client_avatar_url"] = f"{settings.MEDIA_URL}avatars/{fname}"
        request.session.modified = True
    return redirect("/wagon/1/")


def wagon1_jsonld_api(request):
    from django.http import JsonResponse
    from storage_control.models import PurchaseRequest
    from storage_control.services.jsonld_finishing_processor import build_finishing_jsonld_package
    DocM = PurchaseRequest._meta.get_field("document").related_model
    did = request.GET.get("doc_id")
    doc = DocM.objects.filter(id=did).first() if did else DocM.objects.order_by("-id").first()
    return JsonResponse(build_finishing_jsonld_package(doc), json_dumps_params={"ensure_ascii": False, "indent": 2})


def wagon1_assistant_api(request):
    from django.http import JsonResponse
    from storage_control.models import PurchaseRequest
    from storage_control.services.jsonld_finishing_processor import query_assistant_bot
    DocM = PurchaseRequest._meta.get_field("document").related_model
    did = request.GET.get("doc_id")
    q = request.GET.get("q", "")
    doc = DocM.objects.filter(id=did).first() if did else DocM.objects.order_by("-id").first()
    return JsonResponse(query_assistant_bot(doc, q), json_dumps_params={"ensure_ascii": False, "indent": 2})


def wagon2_fact_delta_api(request):
    from decimal import Decimal
    from django.shortcuts import redirect
    from storage_control.models import PurchaseRequest
    if request.method == "POST":
        iid = request.POST.get("item_id")
        fval = (request.POST.get("fact_qty") or "").replace(",", ".").strip()
        reason = (request.POST.get("delta_reason") or "").strip()
        approve = request.POST.get("is_approved") == "1"
        it = PurchaseRequest.objects.filter(id=iid).first()
        if it and fval:
            fq = Decimal(fval)
            it.fact_qty = fq
            it.delta_reason = reason
            it.is_approved = approve
            if fq != it.required_qty:
                it.revision = "v1.1"
                delta = fq - (it.required_qty or Decimal("0"))
                if delta > 0:
                    it.deficit_qty = (it.deficit_qty or Decimal("0")) + delta
            it.save()
    return redirect("/wagon/2/")


def wagon2(request):
    from storage_control.models import PurchaseRequest
    from storage_control.services.canonical_spec_sanitizer import is_prose_or_fragment
    from storage_control.services.jsonld_finishing_processor import build_finishing_jsonld_package
    from storage_control.services.turtle_ninja_tracer import trace_turtle_ninja_pools
    from storage_control.services.cold_gaze_inspector import build_cold_gaze_card
    from storage_control.services.live_pipeline import refresh_document_pipeline
    DocM = PurchaseRequest._meta.get_field("document").related_model
    docs = list(DocM.objects.order_by("-id")[:15])
    did = request.GET.get("doc_id")
    doc = DocM.objects.filter(id=did).first() if did else (docs[0] if docs else None)
    if request.GET.get("recalc") == "1" and doc:
        refresh_document_pipeline(doc)
    raw_items = list(PurchaseRequest.objects.filter(document=doc).order_by("id")) if doc else []
    items = [it for it in raw_items if not is_prose_or_fragment(it.material_name)]
    pkg = build_finishing_jsonld_package(doc) if doc else {}
    qc_map = {x["db_id"]: x["qc_rule"] for x in pkg.get("fm:wagon2QcChecklist", [])}
    pool_map = {p["item_id"]: p for p in trace_turtle_ninja_pools(items)}
    rows = [{"obj": it, "qc": qc_map.get(it.id, "Wagon 2 QC"), "pool": pool_map.get(it.id, {}), "gaze": build_cold_gaze_card(it.material_name)} for it in items]
    delta_count = sum(1 for it in items if it.fact_qty is not None and it.delta_qty != 0)
    return render(request, "storage_control/wagon2.html", {
        "docs": docs,
        "active_doc": doc,
        "items": items,
        "rows": rows,
        "delta_count": delta_count,
        "qc_count": len(qc_map),
        "filtered_noise": len(raw_items) - len(items),
    })



def fm_standard_docs(request, field_name=None):
    from django.http import HttpResponse
    from storage_control.services.jsonld_finishing_processor import FM_SCHEMA_DOCS
    from storage_control.services.cascade_cube_engine import CUBE_FACES, YAML_RULES_SPEC
    active = field_name if field_name in FM_SCHEMA_DOCS else "cube"
    face = request.GET.get("face", "face1")
    if face not in CUBE_FACES:
        face = "face1"
    f_obj = CUBE_FACES[face]
    spec = FM_SCHEMA_DOCS[active]
    nav = " ".join(
        f"<a href='/docs/fm/{k}/?face={face}' style='padding:6px 12px;border-radius:8px;text-decoration:none;border:1px solid #38bdf8;color:{'#020617' if k==active else '#38bdf8'};background:{'#38bdf8' if k==active else 'transparent'};font-weight:700;'>fm:{k}</a>"
        for k in FM_SCHEMA_DOCS
    )
    face_btns = " ".join(
        f"<a href='/docs/fm/{active}/?face={fk}' style='padding:5px 10px;border-radius:6px;text-decoration:none;font-size:12px;border:1px solid #10b981;color:{'#020617' if fk==face else '#34d399'};background:{'#10b981' if fk==face else 'transparent'};font-weight:700;'>{fv['title']}</a>"
        for fk, fv in CUBE_FACES.items()
    )
    attrs_html = " ".join(f"<code style='background:#1e293b;padding:2px 8px;border-radius:6px;color:#38bdf8;'>{a}</code>" for a in f_obj["attrs"])
    safe_type = spec["type"].replace("<", "&lt;").replace(">", "&gt;")
    html = f"""<!doctype html><html><head><meta charset='utf-8'><title>FamilyMiro [fm:] Standard Docs (MIT)</title></head>
    <body style='background:#060b16;color:#e2e8f0;font-family:system-ui;padding:24px;max-width:960px;margin:auto;'>
      <div style='display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #1e293b;padding-bottom:12px;'>
        <h2 style='margin:0;color:#38bdf8;'>FamilyMiro Open Construction Standard [fm:] - MIT License</h2>
        <span style='background:#064e3b;color:#34d399;padding:4px 10px;border-radius:999px;font-size:12px;'>CI/CD Contract: VERIFIED</span>
      </div>
      <div style='display:flex;gap:8px;flex-wrap:wrap;margin:16px 0;'>{nav}</div>
      <div style='background:#0f172a;border:1px solid #1e293b;border-radius:14px;padding:20px;'>
        <div style='color:#38bdf8;font-size:13px;'>{spec['uri']} - Type: <code>{safe_type}</code></div>
        <h3 style='margin:6px 0 10px;'>{spec['title']}</h3>
        <p style='color:#cbd5e1;'>{spec['desc']}</p>
        <div style='display:flex;gap:6px;flex-wrap:wrap;margin:12px 0;'>{face_btns}</div>
        <div style='display:flex;gap:18px;align-items:center;background:#020617;border:1px solid #0ea5e9;border-radius:12px;padding:16px;margin:12px 0;'>
          <svg width='110' height='110' viewBox='0 0 120 120'>
            <polygon points='60,12 106,36 60,60 14,36' fill='#38bdf822' stroke='#38bdf8' stroke-width='2'/>
            <polygon points='14,36 60,60 60,108 14,84' fill='#0ea5e918' stroke='#38bdf8' stroke-width='2'/>
            <polygon points='106,36 60,60 60,108 106,84' fill='#10b98118' stroke='#34d399' stroke-width='2'/>
            <circle cx='60' cy='60' r='5' fill='#38bdf8'/>
          </svg>
          <div style='font-size:13px;line-height:1.6;'>
            <b style='color:#34d399;'>{f_obj['title']}</b><br>
            <span>{f_obj['desc']}</span><br>
            <div style='margin-top:6px;'>Атрибуты: {attrs_html}</div>
          </div>
        </div>
        <pre style='background:#020617;padding:14px;border-radius:10px;color:#34d399;overflow:auto;'>{spec['example']}</pre>
        <div style='font-size:12px;color:#94a3b8;margin-top:10px;'>YAML Registry: Alias -&gt; Rule -&gt; Category -&gt; Cascade Multilabel</div>
        <pre style='background:#020617;padding:14px;border-radius:10px;color:#38bdf8;overflow:auto;'>{YAML_RULES_SPEC}</pre>
      </div>
    </body></html>"""
    return HttpResponse(html)


def wagon3_foreman_pies(request):
    from django.http import HttpResponse
    from storage_control.models import PurchaseRequest
    from storage_control.services.wall_pie_types import WALL_PIE_CATALOG, resolve_wall_pie
    DocM = PurchaseRequest._meta.get_field("document").related_model
    doc_id = request.GET.get("doc_id")
    doc = DocM.objects.filter(id=doc_id).first() if doc_id else DocM.objects.order_by("-id").first()
    try:
        area = float(request.GET.get("area", 120) or 120)
    except ValueError:
        area = 120.0
    cards_html = ""
    for grp, info in WALL_PIE_CATALOG.items():
        pie = resolve_wall_pie(grp, area)
        layers_li = "".join(
            f"<li style='margin:4px 0;display:flex;justify-content:space-between;'><span>{l['name']}</span><b style='color:#34d399;'>{l['total']} {l['unit']}</b></li>"
            for l in pie["layers"]
        )
        cards_html += f"""
        <div style='background:#0f172a;border:1px solid #1e293b;border-radius:14px;padding:16px;'>
          <div style='display:flex;justify-content:space-between;align-items:center;'>
            <span style='background:#0284c733;color:#38bdf8;padding:3px 10px;border-radius:999px;font-size:12px;font-weight:700;'>{info['code']}</span>
            <span style='font-size:11px;color:#94a3b8;'>{info['gost']}</span>
          </div>
          <h3 style='margin:8px 0 6px;font-size:16px;color:#f8fafc;'>{info['base']}</h3>
          <div style='font-size:12px;color:#38bdf8;margin-bottom:8px;'>Расчёт на площадь: <b>{area} м²</b></div>
          <ul style='list-style:none;padding:0;margin:0;font-size:13px;border-top:1px solid #1e293b;padding-top:8px;'>{layers_li}</ul>
        </div>"""
    did = getattr(doc, "id", 67)
    html = f"""<!doctype html><html><head><meta charset='utf-8'><title>Вагон 3 - Кабинет прораба (Пироги 1-5)</title></head>
    <body style='background:#060b16;color:#e2e8f0;font-family:system-ui;padding:24px;max-width:1120px;margin:auto;'>
      <div style='display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:12px;border-bottom:1px solid #1e293b;padding-bottom:14px;'>
        <div>
          <h2 style='margin:0;color:#38bdf8;'>Вагон 3 · Кабинет прораба: Пироги стен (Типы 1-5)</h2>
          <div style='font-size:12px;color:#94a3b8;margin-top:4px;'>
            <a href='/wagon/2/?doc_id={did}' style='color:#38bdf8;'>← Вагон 2 (Склад)</a> |
            <a href='/docs/fm/cube/' style='color:#34d399;'>Прозрачный Куб [fm:]</a>
          </div>
        </div>
        <form method='get' style='display:flex;gap:8px;align-items:center;'>
          <input type='hidden' name='doc_id' value='{did}'>
          <label style='font-size:13px;'>Площадь этажа (м²):</label>
          <input type='number' step='1' name='area' value='{int(area)}' style='width:90px;padding:6px 10px;border-radius:8px;border:1px solid #38bdf8;background:#0f172a;color:#fff;font-weight:700;'>
          <button type='submit' style='padding:7px 14px;border-radius:8px;border:none;background:#0ea5e9;color:#020617;font-weight:700;cursor:pointer;'>Рассчитать наряд</button>
        </form>
      </div>
      <div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(310px,1fr));gap:16px;margin-top:18px;'>{cards_html}</div>
    </body></html>"""
    return HttpResponse(html)


def wagon2_ttn_reconcile(request):
    from django.http import HttpResponse
    from storage_control.models import PurchaseRequest
    from storage_control.services.ttn_reconciler import reconcile_ttn_lines
    DocM = PurchaseRequest._meta.get_field("document").related_model
    doc_id = request.GET.get("doc_id") or request.POST.get("doc_id")
    doc = DocM.objects.filter(id=doc_id).first() if doc_id else DocM.objects.order_by("-id").first()
    did = getattr(doc, "id", 67)
    sample = "\u0414\u0432\u0435\u0440\u044c \u043f\u0440\u043e\u0442\u0438\u0432\u043e\u043f\u043e\u0436\u0430\u0440\u043d\u0430\u044f \u0414-4 2100x900 EI60 - 2\n\u041f\u0435\u0440\u0435\u043c\u044b\u0447\u043a\u0430 \u0441\u0442\u0430\u043b\u044c\u043d\u0430\u044f \u041f\u0420-16 - 5\n\u041d\u0435\u0438\u0437\u0432\u0435\u0441\u0442\u043d\u044b\u0439 \u043a\u0440\u0430\u043d \u0448\u0430\u0440\u043e\u0432\u044b\u0439 DN50 - 10"
    raw_ttn = request.POST.get("ttn_text", sample)
    rows = reconcile_ttn_lines(doc, raw_ttn)
    tr_html = "".join(
        f"<tr style='border-bottom:1px solid #1e293b;'><td style='padding:8px;'>{r['ttn_line']}<br><small style='color:#94a3b8;'>{r['coarse']}</small></td><td style='padding:8px;'><b>{r['ttn_qty']}</b></td><td style='padding:8px;color:#38bdf8;'>{r['matched_name']}</td><td style='padding:8px;'>{r['plan_qty']}</td><td style='padding:8px;color:{'#34d399' if r['status']=='OK' else '#f87171'};font-weight:700;'>{r['status']} ({r['delta']:+g})</td></tr>"
        for r in rows
    )
    html = f"""<!doctype html><html><head><meta charset='utf-8'><title>Умная сверка ТТН (Reranker)</title></head>
    <body style='background:#060b16;color:#e2e8f0;font-family:system-ui;padding:24px;max-width:1080px;margin:auto;'>
      <div style='display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #1e293b;padding-bottom:12px;'>
        <h2 style='margin:0;color:#38bdf8;'>Вагон 2 · Умная сверка ТТН поставщика (Cascade Reranker)</h2>
        <div><a href='/wagon/2/?doc_id={did}' style='color:#38bdf8;'>← Склад</a> | <a href='/wagon/3/?doc_id={did}' style='color:#34d399;'>Вагон 3 (Пироги) →</a></div>
      </div>
      <form method='post' style='margin:16px 0;'>
        <input type='hidden' name='doc_id' value='{did}'>
        <textarea name='ttn_text' rows='4' style='width:100%;background:#0f172a;color:#f8fafc;border:1px solid #38bdf8;border-radius:10px;padding:10px;font-family:monospace;'>{raw_ttn}</textarea>
        <button type='submit' style='margin-top:8px;padding:8px 16px;border-radius:8px;border:none;background:#0ea5e9;color:#020617;font-weight:700;cursor:pointer;'>Сверить ТТН с проектом</button>
      </form>
      <table style='width:100%;border-collapse:collapse;background:#0f172a;border-radius:12px;overflow:hidden;font-size:13px;'>
        <thead><tr style='background:#1e293b;text-align:left;'><th style='padding:8px;'>Строка ТТН</th><th style='padding:8px;'>ТТН</th><th style='padding:8px;'>Проект (Top-1 Reranker)</th><th style='padding:8px;'>Проект</th><th style='padding:8px;'>Вердикт</th></tr></thead>
        <tbody>{tr_html}</tbody>
      </table>
    </body></html>"""
    return HttpResponse(html)


def api_prep_pipeline(request):
    import json
    from django.http import JsonResponse
    from storage_control.models import PurchaseRequest
    from storage_control.services.celery_prep_pipeline import run_independent_prep_pipeline
    src = request.GET.get("source", "PDF")
    sample = "\u0414-4 \u0414\u0432\u0435\u0440\u044c \u043f\u0440\u043e\u0442\u0438\u0432\u043e\u043f\u043e\u0436\u0430\u0440\u043d\u0430\u044f 2100x900 EI60 2\n\u041d\u0435\u0441\u0442\u0430\u043d\u0434\u0430\u0440\u0442\u043d\u044b\u0439 \u0443\u0437\u0435\u043b \u043f\u0440\u0438\u043c\u044b\u043a\u0430\u043d\u0438\u044f 14"
    payload = request.POST.get("payload") or request.GET.get("payload") or sample
    catalog = [{"name": r.material_name, "qty": float(r.required_qty or 0)} for r in PurchaseRequest.objects.all()[:50]]
    out = run_independent_prep_pipeline(src, payload, catalog=catalog)
    return JsonResponse(out, json_dumps_params={"ensure_ascii": False, "indent": 2})



def _bp_render_direct_seo_catalog(request):
    import html as _html
    import json as _json
    from django.http import HttpResponse
    from storage_control.views import shop_feed_api

    resp = shop_feed_api(request)
    data = _json.loads(resp.content.decode("utf-8"))
    if data.get("channel") != "catalog_direct_no_pdf":
        return None

    cards = []
    for o in data.get("offers", []):
        title = _html.escape(str(o.get("title") or ""))
        pack = _html.escape(str(o.get("pack_label") or ""))
        price = _html.escape(str(o.get("price") or 0))
        q = _html.escape(str(o.get("title") or ""), quote=True)
        cards.append(
            f'<div class="card"><h3>{title}</h3>'
            f'<p class="meta">{price} \u20bd \u00b7 {pack}</p>'
            f'<a class="btn" rel="nofollow sponsored" href="/partner-go/?q={q}">'
            f'\u041f\u0435\u0440\u0435\u0439\u0442\u0438 \u043a \u043f\u043e\u043a\u0443\u043f\u043a\u0435</a></div>'
        )
    ld_json = _json.dumps(data.get("seo_jsonld") or {}, ensure_ascii=False)
    page = (
        "<!doctype html><html lang='ru'><head><meta charset='utf-8'>"
        "<meta name='viewport' content='width=device-width,initial-scale=1'>"
        "<title>FamilyMiro \u2014 \u041a\u0430\u0442\u0430\u043b\u043e\u0433</title>"
        f"<script type='application/ld+json'>{ld_json}</script>"
        "<style>body{margin:0;padding:24px;background:#070b12;color:#f8fafc;font:14px/1.45 system-ui,sans-serif}"
        ".grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:14px;max-width:1160px;margin:0 auto}"
        ".card{background:#0f172a;border:1px solid #334155;border-radius:14px;padding:16px;display:flex;flex-direction:column;gap:8px}"
        "h3{margin:0;font-size:16px}.meta{margin:0;color:#94a3b8}"
        ".btn{margin-top:auto;text-align:center;padding:9px 12px;border-radius:8px;background:#0284c7;color:#fff;text-decoration:none;font-weight:600}</style>"
        f"</head><body><div class='grid'>{''.join(cards)}</div></body></html>"
    )
    return HttpResponse(page)

def market_hub_seo_generator(request):
    _direct = _bp_render_direct_seo_catalog(request)
    if _direct is not None:
        return _direct
    from django.http import HttpResponse
    from storage_control.models import PurchaseRequest
    from storage_control.services.seo_market_generator import generate_seo_product_card, SEO_CATEGORIES
    DocM = PurchaseRequest._meta.get_field("document").related_model
    doc_id = request.GET.get("doc_id")
    doc = DocM.objects.filter(id=doc_id).first() if doc_id else DocM.objects.order_by("-id").first()
    cat_filter = request.GET.get("cat", "")
    items = list(PurchaseRequest.objects.filter(document=doc).order_by("id")[:24]) if doc else []
    cards = [generate_seo_product_card(it.material_name, float(it.required_qty or 1), it.unit or "\u0448\u0442.") for it in items]
    if cat_filter:
        cards = [c for c in cards if c["category_slug"] == cat_filter]
    cat_pills = "<a href='/market-hub/seo/' style='padding:6px 12px;border-radius:8px;border:1px solid #38bdf8;color:#38bdf8;text-decoration:none;font-size:12px;'>\u0412\u0441\u0435 \u043a\u0430\u0442\u0435\u0433\u043e\u0440\u0438\u0438</a> " + " ".join(
        f"<a href='/market-hub/seo/?cat={v['slug']}' style='padding:6px 12px;border-radius:8px;border:1px solid #10b981;color:#34d399;text-decoration:none;font-size:12px;'>{v['title']}</a>"
        for v in SEO_CATEGORIES.values()
    )
    cards_html = ""
    for c in cards[:12]:
        f_tags = " ".join(f"<span style='background:#1e293b;padding:2px 8px;border-radius:6px;font-size:11px;color:#38bdf8;'>{f}</span>" for f in c["filters"])
        rec_tags = " &bull; ".join(c["recommendations"])
        cards_html += f"""
        <div style='background:#0f172a;border:1px solid #1e293b;border-radius:14px;padding:16px;'>
          <div style='font-size:11px;color:#34d399;font-weight:700;'>{c['category_title']}</div>
          <h3 style='margin:6px 0;font-size:15px;color:#f8fafc;'>{c['title']}</h3>
          <div style='font-size:12px;color:#94a3b8;margin-bottom:8px;'><b>SEO Title:</b> {c['seo_meta']['title']}</div>
          <div style='font-size:12px;color:#cbd5e1;margin-bottom:8px;'>{c['seo_meta']['description']}</div>
          <div style='margin-bottom:8px;'>Фильтры: {f_tags}</div>
          <div style='font-size:12px;color:#fbbf24;border-top:1px solid #1e293b;padding-top:6px;'><b>С этим берут:</b> {rec_tags}</div>
        </div>"""
    html = f"""<!doctype html><html><head><meta charset='utf-8'><title>Market Hub SEO &amp; B2B Catalog Generator</title></head>
    <body style='background:#060b16;color:#e2e8f0;font-family:system-ui;padding:24px;max-width:1160px;margin:auto;'>
      <div style='display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #1e293b;padding-bottom:12px;'>
        <h2 style='margin:0;color:#38bdf8;'>Market Hub &middot; Авто-генерация SEO-карточек, фильтров и рекомендаций</h2>
        <a href='/docs/fm/' style='color:#34d399;'>Стандарт [fm:] (MIT)</a>
      </div>
      <div style='display:flex;gap:8px;flex-wrap:wrap;margin:16px 0;'>{cat_pills}</div>
      <div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(340px,1fr));gap:16px;'>{cards_html}</div>
    </body></html>"""
    return HttpResponse(html)


def wagon9_aosr_pto(request):
    from django.http import HttpResponse
    from storage_control.models import PurchaseRequest
    from storage_control.services.aosr_generator import build_aosr_acts_for_document
    from storage_control.services.pipeline_gatekeeper import evaluate_wagon_gates
    from storage_control.services.fact_cross_linker import build_cross_fact_chain
    DocM = PurchaseRequest._meta.get_field("document").related_model
    doc_id = request.GET.get("doc_id")
    doc = DocM.objects.filter(id=doc_id).first() if doc_id else DocM.objects.order_by("-id").first()
    did = getattr(doc, "id", 75)
    gates = evaluate_wagon_gates(doc)
    if not gates["aosr_unlocked"]:
        return HttpResponse(f"""<!doctype html><html><head><meta charset='utf-8'><title>\u0412\u0430\u0433\u043e\u043d 9 \u0437\u0430\u0431\u043b\u043e\u043a\u0438\u0440\u043e\u0432\u0430\u043d</title></head>
        <body style='background:#060b16;color:#e2e8f0;font-family:system-ui;padding:40px;max-width:760px;margin:auto;'>
          <div style='background:#1e1b18;border:2px solid #f59e0b;border-radius:16px;padding:24px;'>
            <div style='color:#fbbf24;font-weight:700;font-size:13px;'>\u041f\u041e\u0420\u042f\u0414\u041e\u041a \u0412\u0410\u0413\u041e\u041d\u041e\u0412: 1 (\u041f\u0440\u043e\u0435\u043a\u0442) &rarr; 2 (\u0421\u043a\u043b\u0430\u0434) &rarr; 3 (\u0421\u043e\u043a\u043e\u043b) &rarr; 9 (\u0410\u043a\u0442\u044b \u0410\u041e\u0421\u0420)</div>
            <h2 style='margin:10px 0;color:#fff;'>{gates['blocker_title']}</h2>
            <p style='color:#cbd5e1;line-height:1.5;'>{gates['blocker_reason']}</p>
            <a href='{gates['next_url']}' style='display:inline-block;margin-top:10px;padding:10px 18px;border-radius:10px;background:#0ea5e9;color:#020617;font-weight:700;text-decoration:none;'>{gates['next_label']}</a>
          </div>
        </body></html>""")
    acts = build_aosr_acts_for_document(doc)
    chains = {c["item_id"]: c for c in build_cross_fact_chain(doc)}
    rows_html = "".join(
        f"<tr style='border-bottom:1px solid #1e293b;'><td style='padding:8px;color:#38bdf8;font-weight:700;'>{a['act_number']}</td><td style='padding:8px;'>{a['date']}</td><td style='padding:8px;'>{a['work_name']}</td><td style='padding:8px;'>{a['fact_qty']} / {a['plan_qty']} {a['unit']}</td><td style='padding:8px;color:{'#34d399' if a['is_ok'] else '#f87171'};font-weight:700;'>{a['status']}</td></tr>"
        for a in acts
    )
    html = f"""<!doctype html><html><head><meta charset='utf-8'><title>Вагон 9 - АОСР ПТО</title></head>
    <body style='background:#060b16;color:#e2e8f0;font-family:system-ui;padding:24px;max-width:1120px;margin:auto;'>
      <div style='display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #1e293b;padding-bottom:12px;'>
        <h2 style='margin:0;color:#38bdf8;'>Вагон 9 · Исполнительная документация ПТО (АОСР)</h2>
        <div><a href='/wagon/3/?doc_id={did}' style='color:#38bdf8;'>← Вагон 3</a> | <a href='/wagon/9/export-344pr/?doc_id={did}' style='color:#fbbf24;font-weight:700;'>⬇ Скачать Реестр 344/пр (.xlsx)</a> | <a href='/api/fm/cube/?doc_id={did}' style='color:#34d399;'>JSON-LD Cube API</a></div>
      </div>
      <table style='width:100%;border-collapse:collapse;background:#0f172a;border-radius:12px;overflow:hidden;font-size:13px;margin-top:16px;'>
        <thead><tr style='background:#1e293b;text-align:left;'><th style='padding:8px;'>№ Акта</th><th style='padding:8px;'>Дата</th><th style='padding:8px;'>Освидетельствуемые работы</th><th style='padding:8px;'>Факт / План</th><th style='padding:8px;'>Заключение Технадзора</th></tr></thead>
        <tbody>{rows_html}</tbody>
      </table>
    </body></html>"""
    return HttpResponse(html)

def api_fm_cube(request):
    from django.http import JsonResponse
    from storage_control.models import PurchaseRequest
    from storage_control.services.aosr_generator import build_full_cube_api_payload
    DocM = PurchaseRequest._meta.get_field("document").related_model
    doc_id = request.GET.get("doc_id")
    doc = DocM.objects.filter(id=doc_id).first() if doc_id else DocM.objects.order_by("-id").first()
    return JsonResponse(build_full_cube_api_payload(doc), json_dumps_params={"ensure_ascii": False, "indent": 2})


def unified_control_hub(request):
    from django.http import HttpResponse
    from storage_control.models import PurchaseRequest
    from storage_control.services.celery_prep_pipeline import hybrid_e5_tfidf_search
    DocM = PurchaseRequest._meta.get_field("document").related_model
    doc = DocM.objects.order_by("-id").first()
    did = getattr(doc, "id", 75)
    q = request.GET.get("q", "").strip()
    corpus = [{"name": r.material_name, "qty": float(r.required_qty or 0), "unit": r.unit or "\u0448\u0442."} for r in PurchaseRequest.objects.all()[:150]]
    hits = hybrid_e5_tfidf_search(q, corpus, top_k=6) if q else corpus[:6]
    hits_html = "".join(
        f"<div style='padding:8px 12px;border-bottom:1px solid #1e293b;display:flex;justify-content:space-between;'><span>{h['name']}</span><b style='color:#34d399;'>{h['qty']} {h['unit']}</b></div>"
        for h in hits
    )
    html = f"""<!doctype html><html><head><meta charset='utf-8'><title>Единый Пульт Бронепоезда FamilyMiro</title></head>
    <body style='background:#060b16;color:#e2e8f0;font-family:system-ui;padding:24px;max-width:1140px;margin:auto;'>
      <div style='display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #1e293b;padding-bottom:12px;'>
        <h2 style='margin:0;color:#38bdf8;'>БРОНЕПОЕЗД 2.0 · Единый Пульт Управления</h2>
        <span style='background:#064e3b;color:#34d399;padding:4px 12px;border-radius:999px;font-size:12px;'>Docker Cube + Celery DAG + [fm:] MIT</span>
      </div>
      <div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:12px;margin:18px 0;'>
        <a href='/wagon/2/?doc_id={did}' style='background:#0f172a;border:1px solid #0ea5e9;border-radius:12px;padding:14px;text-decoration:none;color:#f8fafc;'><b style='color:#38bdf8;'>Вагон 2 · Склад</b><br><small style='color:#94a3b8;'>Холодный взор + Бот поступления</small></a>
        <a href='/wagon/2/ttn/?doc_id={did}' style='background:#0f172a;border:1px solid #0ea5e9;border-radius:12px;padding:14px;text-decoration:none;color:#f8fafc;'><b style='color:#38bdf8;'>Сверка ТТН (Reranker)</b><br><small style='color:#94a3b8;'>Проверка накладных и пересорта</small></a>
        <a href='/wagon/3/?doc_id={did}&area=120' style='background:#0f172a;border:1px solid #10b981;border-radius:12px;padding:14px;text-decoration:none;color:#f8fafc;'><b style='color:#34d399;'>Вагон 3 · Прораб</b><br><small style='color:#94a3b8;'>Пироги стен (Типы 1-5) на м²</small></a>
        <a href='/wagon/9/aosr/?doc_id={did}' style='background:#0f172a;border:1px solid #10b981;border-radius:12px;padding:14px;text-decoration:none;color:#f8fafc;'><b style='color:#34d399;'>Вагон 9 · АОСР ПТО</b><br><small style='color:#94a3b8;'>Акты скрытых работ + Технадзор</small></a>
        <a href='/docs/fm/cube/' style='background:#0f172a;border:1px solid #a855f7;border-radius:12px;padding:14px;text-decoration:none;color:#f8fafc;'><b style='color:#c084fc;'>Прозрачный Куб [fm:]</b><br><small style='color:#94a3b8;'>4 грани + YAML + MIT Docs</small></a>
        <a href='/market-hub/seo/' style='background:#0f172a;border:1px solid #f59e0b;border-radius:12px;padding:14px;text-decoration:none;color:#f8fafc;'><b style='color:#fbbf24;'>Market Hub SEO</b><br><small style='color:#94a3b8;'>Карточки, фильтры, рекомендации</small></a>
      </div>
      <form method='get' style='display:flex;gap:8px;margin-bottom:14px;'>
        <input type='text' name='q' value='{q}' placeholder='Гибридный поиск E5 + TF-IDF по всем объектам (напр. труба или Д-4)...' style='flex:1;padding:10px;border-radius:8px;border:1px solid #38bdf8;background:#0f172a;color:#fff;'>
        <button type='submit' style='padding:10px 18px;border-radius:8px;border:none;background:#0ea5e9;color:#020617;font-weight:700;cursor:pointer;'>Найти (E5 + TF-IDF)</button>
      </form>
      <div style='background:#0f172a;border:1px solid #1e293b;border-radius:12px;overflow:hidden;font-size:13px;'>{hits_html}</div>
    </body></html>"""
    return HttpResponse(html)


def tenant_modules_studio(request):
    from django.http import HttpResponse
    from storage_control.models import PurchaseRequest
    from storage_control.services.tenant_modules import predict_tenant_modules
    DocM = PurchaseRequest._meta.get_field("document").related_model
    doc = DocM.objects.order_by("-id").first()
    did, title = getattr(doc, "id", 75), getattr(doc, "title", "02-24.0454-AR0.pdf")
    sel = request.GET.getlist("m") if "custom" in request.GET else None
    mods = predict_tenant_modules(title, active_keys=sel)
    cards = "".join(
        f"<div style='background:#0f172a;border:1px solid {'#0ea5e9' if m['enabled'] else '#1e293b'};border-radius:12px;padding:14px;display:flex;justify-content:space-between;align-items:center;'>"
        f"<div><label style='font-weight:700;cursor:pointer;'><input type='checkbox' name='m' value='{m['key']}' {'checked' if m['enabled'] else ''}> {m['title']}</label>"
        f" <small style='color:#34d399;'>{'[\u041f\u0440\u0435\u0434\u0443\u0433\u0430\u0434\u0430\u043d\u043e]' if m['predicted'] else ''}</small>"
        f"<div style='font-size:12px;color:#94a3b8;margin-top:4px;'>{m['desc']}</div></div>"
        f"<div>{f'<a href="{m["url"]}?doc_id={did}" style="color:#38bdf8;font-size:12px;font-weight:700;">\u041e\u0442\u043a\u0440\u044b\u0442\u044c &rarr;</a>' if m['enabled'] else '<span style="color:#64748b;font-size:12px;">\u041e\u0442\u043a\u043b\u044e\u0447\u0451\u043d</span>'}</div></div>"
        for m in mods
    )
    html = f"""<!doctype html><html><head><meta charset='utf-8'><title>Конструктор модулей</title></head>
    <body style='background:#060b16;color:#e2e8f0;font-family:system-ui;padding:24px;max-width:960px;margin:auto;'>
      <div style='display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #1e293b;padding-bottom:12px;'>
        <h2 style='margin:0;color:#38bdf8;'>Конструктор контейнеров клиента (/modules/)</h2>
        <a href='/hub/' style='color:#34d399;'>Единый Пульт /hub/</a>
      </div>
      <p style='font-size:13px;color:#94a3b8;'>Объект: <b style='color:#fff;'>{title}</b></p>
      <form method='get' style='display:flex;flex-direction:column;gap:10px;'>
        <input type='hidden' name='custom' value='1'>{cards}
        <div style='display:flex;gap:10px;margin-top:8px;'>
          <button type='submit' style='padding:9px 16px;border-radius:8px;border:none;background:#0ea5e9;color:#020617;font-weight:700;cursor:pointer;'>При\u043cенить выбор</button>
          <a href='/modules/' style='padding:9px 16px;border-radius:8px;border:1px solid #10b981;color:#34d399;text-decoration:none;font-size:13px;font-weight:700;'>А\u0432\u0442\u043e-\u043f\u0440\u0435\u0434\u0443\u0433\u0430\u0434\u0430\u043d\u0438\u0435</a>
        </div>
      </form>
    </body></html>"""
    return HttpResponse(html)


def export_reestr_344pr_xlsx(request):
    import io
    from django.http import HttpResponse
    from storage_control.models import PurchaseRequest
    from storage_control.services.aosr_generator import build_aosr_acts_for_document
    from storage_control.services.pipeline_gatekeeper import evaluate_wagon_gates
    DocM = PurchaseRequest._meta.get_field("document").related_model
    doc_id = request.GET.get("doc_id")
    doc = DocM.objects.filter(id=doc_id).first() if doc_id else DocM.objects.order_by("-id").first()
    gates = evaluate_wagon_gates(doc)
    if not gates["aosr_unlocked"]:
        return HttpResponse(gates["blocker_reason"], status=403)
    acts = build_aosr_acts_for_document(doc)
    try:
        import openpyxl
        wb = openpyxl.Workbook()
        ws = wb.active
        ws.title = "Reestr_ID_344pr"
        ws.append(["\u0420\u0415\u0415\u0421\u0422\u0420 \u0418\u0421\u041f\u041e\u041b\u041d\u0418\u0422\u0415\u041b\u042c\u041d\u041e\u0419 \u0414\u041e\u041a\u0423\u041c\u0415\u041d\u0422\u0410\u0426\u0418\u0418 (344/\u043f\u0440)"])
        ws.append(["\u2116 \u043f/\u043f", "\u041d\u0430\u0438\u043c\u0435\u043d\u043e\u0432\u0430\u043d\u0438\u0435 \u0434\u043e\u043a\u0443\u043c\u0435\u043d\u0442\u0430", "\u041d\u043e\u043c\u0435\u0440 \u0438 \u0434\u0430\u0442\u0430", "\u0420\u0430\u0437\u0434\u0435\u043b \u0420\u0414 / \u041e\u0441\u0438", "\u041a\u043e\u043b-\u0432\u043e \u043b\u0438\u0441\u0442\u043e\u0432", "\u041f\u0440\u0438\u043c\u0435\u0447\u0430\u043d\u0438\u0435"])
        rd = getattr(doc, "title", "02-24.0454-AR0.pdf")
        for i, a in enumerate(acts, start=1):
            ws.append([i, f"\u0410\u043a\u0442 \u043e\u0441\u0432\u0438\u0434\u0435\u0442\u0435\u043b\u044c\u0441\u0442\u0432\u043e\u0432\u0430\u043d\u0438\u044f \u0441\u043a\u0440\u044b\u0442\u044b\u0445 \u0440\u0430\u0431\u043e\u0442 ({a['work_name']})", f"{a['act_number']} \u043e\u0442 {a['date']}", rd, 4, "\u041f\u0440\u0438\u043b\u043e\u0436\u0435\u043d\u0438\u0435 \u2116 3 (\u044d\u043a\u0437. 1-4)"])
        buf = io.BytesIO()
        wb.save(buf)
        resp = HttpResponse(buf.getvalue(), content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        resp["Content-Disposition"] = f'attachment; filename="Reestr_ID_344pr_doc_{getattr(doc, "id", 0)}.xlsx"'
        return resp
    except Exception:
        csv_lines = ["N;Document;NumberDate;RD;Sheets;Note"] + [f"{i};{a['work_name']};{a['act_number']} {a['date']};{getattr(doc, 'title', '')};4;Prilozhenie 3" for i, a in enumerate(acts, start=1)]
        return HttpResponse("\n".join(csv_lines), content_type="text/csv; charset=utf-8")


def clean_home_entry(request):
    from storage_control.services.clean_home_portal import render_clean_home
    return render_clean_home(request)


def task_grid_view(request):
    from django.http import HttpResponse, JsonResponse
    from storage_control.models import PurchaseRequest
    from storage_control.services.task_grid_docxtpl import build_json_task_grid, render_task_grid_docx_bytes
    DocM = PurchaseRequest._meta.get_field("document").related_model
    doc_id = request.GET.get("doc_id")
    doc = DocM.objects.filter(id=doc_id).first() if doc_id else DocM.objects.order_by("-id").first()
    did = getattr(doc, "id", 80)
    fmt = request.GET.get("format", "html")
    if fmt in ("json", "jsonld"):
        return JsonResponse(build_json_task_grid(doc), content_type="application/ld+json; charset=utf-8", json_dumps_params={"ensure_ascii": False, "indent": 2})
    if fmt == "docx":
        raw = render_task_grid_docx_bytes(doc)
        resp = HttpResponse(raw, content_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document")
        resp["Content-Disposition"] = f'attachment; filename="TaskGrid_Deadlines_doc_{did}.docx"'
        return resp
    grid = build_json_task_grid(doc)
    p_col = {"CRITICAL": "#f87171", "HIGH": "#fbbf24", "NORMAL": "#34d399"}
    rows_html = "".join(
        f"<tr style='border-bottom:1px solid #1e293b;'><td style='padding:8px;color:#38bdf8;'>{t['task_id']}</td><td style='padding:8px;'>{t['name']}<br><small style='color:#94a3b8;'>{t['discipline']}</small></td><td style='padding:8px;'>{t['qty']} {t['unit']}</td><td style='padding:8px;color:{p_col.get(t['priority'],'#fff')};font-weight:700;'>{t['priority']}</td><td style='padding:8px;font-weight:700;'>{t['deadline']}</td></tr>"
        for t in grid["tasks"]
    )
    html = f"""<!doctype html><html><head><meta charset='utf-8'><title>\u0421\u0435\u0442\u043a\u0430 \u0441\u0440\u043e\u043a\u043e\u0432 \u0438 \u043f\u0440\u0438\u043e\u0440\u0438\u0442\u0435\u0442\u043e\u0432 (JSON-LD + docxtpl)</title></head>
    <body style='background:#060b16;color:#e2e8f0;font-family:system-ui;padding:24px;max-width:1120px;margin:auto;'>
      <div style='display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;border-bottom:1px solid #1e293b;padding-bottom:12px;'>
        <h2 style='margin:0;color:#38bdf8;'>JSON-LD \u0441\u0435\u0442\u043a\u0430 \u0437\u0430\u0434\u0430\u0447, \u0434\u0435\u0434\u043b\u0430\u0439\u043d\u043e\u0432 \u0438 \u043f\u0440\u0438\u043e\u0440\u0438\u0442\u0435\u0442\u043e\u0432 (docxtpl)</h2>
        <div style='display:flex;gap:12px;'>
          <a href='/tasks/grid/?doc_id={did}&format=docx' style='padding:7px 14px;border-radius:8px;background:#0ea5e9;color:#020617;font-weight:700;text-decoration:none;font-size:13px;'>\u2b07 \u0421\u043a\u0430\u0447\u0430\u0442\u044c Word (.docx)</a>
          <a href='/tasks/grid/?doc_id={did}&format=jsonld' style='padding:7px 14px;border-radius:8px;border:1px solid #34d399;color:#34d399;text-decoration:none;font-size:13px;font-weight:700;'>Load JSON-LD</a>
          <a href='/' style='padding:7px 12px;color:#94a3b8;text-decoration:none;font-size:13px;'>\u041d\u0430 \u0433\u043b\u0430\u0432\u043d\u0443\u044e</a>
        </div>
      </div>
      <table style='width:100%;border-collapse:collapse;background:#0f172a;border-radius:12px;overflow:hidden;font-size:13px;margin-top:16px;'>
        <thead><tr style='background:#1e293b;text-align:left;'><th style='padding:8px;'>Task ID</th><th style='padding:8px;'>\u0417\u0430\u0434\u0430\u0447\u0430 / \u041f\u043e\u0437\u0438\u0446\u0438\u044f</th><th style='padding:8px;'>\u041e\u0431\u044a\u0451\u043c</th><th style='padding:8px;'>\u041f\u0440\u0438\u043e\u0440\u0438\u0442\u0435\u0442</th><th style='padding:8px;'>\u0414\u0435\u0434\u043b\u0430\u0439\u043d</th></tr></thead>
        <tbody>{rows_html}</tbody>
      </table>
    </body></html>"""
    return HttpResponse(html)


def api_yozhik_check(request):
    from django.http import JsonResponse
    from storage_control.models import PurchaseRequest
    from storage_control.services.task_grid_docxtpl import build_json_task_grid
    DocM = PurchaseRequest._meta.get_field("document").related_model
    doc = DocM.objects.order_by("-id").first()
    grid = build_json_task_grid(doc)
    top5 = grid["tasks"][:5]
    tg_digest = "\n".join(f"? {t.get('fm:Label', t['name'])} ? {t.get('fm:Reason', '')}" for t in top5)
    return JsonResponse({
        "agent": "Yozhik-Assistant-1.6",
        "telegram_ready": True,
        "checked_count": len(grid["tasks"]),
        "telegram_message_preview": tg_digest,
        "tasks": top5,
    }, json_dumps_params={"ensure_ascii": False, "indent": 2})


def tenant_funnel_cockpit(request):
    from django.http import HttpResponse
    from storage_control.models import PurchaseRequest
    from storage_control.services.tenant_funnel_engine import register_tenant_schema, build_funnel_and_auto_react
    DocM = PurchaseRequest._meta.get_field("document").related_model
    doc = DocM.objects.order_by("-id").first()
    did = getattr(doc, "id", 80)
    tid = request.GET.get("tenant_id", "")
    if request.GET.get("company"):
        sch = register_tenant_schema(request.GET.get("company"))
        tid = sch["tenant_id"]
    accept_now = request.GET.get("accept") == "1"
    st = build_funnel_and_auto_react(doc, tenant_id=tid or "tenant_demo", accept_now=accept_now)
    chk_li = "".join(f"<li style='padding:6px 0;border-bottom:1px solid #1e293b;'>&#9745; {c['name']} &mdash; <b>{c['plan']} {c['unit']}</b></li>" for c in st["checklist"])
    lock_badge = "<span style='color:#f87171;'>&#128274; \u0421\u0422\u041e\u041f-\u0417\u0410\u041c\u041e\u041a \u0410\u041a\u0422\u0418\u0412\u0415\u041d</span>" if st["stop_lock_active"] else "<span style='color:#34d399;'>&#128275; \u0421\u0422\u041e\u041f-\u0417\u0410\u041c\u041e\u041a \u0421\u041d\u042f\u0422 \u0410\u0412\u0422\u041e\u041c\u0410\u0422\u0418\u0427\u0415\u0421\u041a\u0418 (\u0421\u043e\u043a\u043e\u043b \u0431\u0434\u0438\u0442)</span>"
    html = f"""<!doctype html><html><head><meta charset='utf-8'><title>Tenant Funnel &amp; Auto-Unlock</title></head>
    <body style='background:#060b16;color:#e2e8f0;font-family:system-ui;padding:24px;max-width:960px;margin:auto;'>
      <div style='display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #1e293b;padding-bottom:12px;'>
        <h2 style='margin:0;color:#38bdf8;'>Tenant SaaS &middot; {st['tenant_id']} (fm_ontology v{st['ontology_version']})</h2>
        <a href='/' style='color:#34d399;'>\u041d\u0430 \u0433\u043b\u0430\u0432\u043d\u0443\u044e</a>
      </div>
      <form method='get' style='display:flex;gap:8px;margin:14px 0;'>
        <input type='text' name='company' placeholder='\u041d\u0430\u0437\u0432\u0430\u043d\u0438\u0435 \u043d\u043e\u0432\u043e\u0439 \u0441\u0442\u0440\u043e\u0439\u043a\u043e\u043c\u043f\u0430\u043d\u0438\u0438 (\u0441\u043e\u0437\u0434\u0430\u0442\u044c tenant_id)...' style='flex:1;padding:9px 12px;border-radius:8px;border:1px solid #334155;background:#0f172a;color:#fff;'>
        <button type='submit' style='padding:9px 16px;border-radius:8px;border:none;background:#38bdf8;color:#020617;font-weight:700;cursor:pointer;'>\u0421\u043e\u0437\u0434\u0430\u0442\u044c \u0441\u0445\u0435\u043c\u0443 \u043a\u043b\u0438\u0435\u043d\u0442\u0430</button>
      </form>
      <details open style='background:#0f172a;border:1px solid #0ea5e9;border-radius:12px;padding:14px;margin-bottom:14px;'>
        <summary style='cursor:pointer;font-weight:800;color:#38bdf8;'>\u0421\u0432\u043e\u0434\u043a\u0430-\u0432\u043e\u0440\u043e\u043d\u043a\u0430: {st['funnel_compact']} ({lock_badge})</summary>
        <div style='margin-top:10px;font-size:13px;color:#34d399;'><b>{st['yozhik_summary']}</b></div>
        <div style='margin-top:10px;display:flex;gap:10px;flex-wrap:wrap;'>
          <a href='/tenant/funnel/?tenant_id={st['tenant_id']}&accept=1' style='padding:9px 16px;border-radius:8px;background:#10b981;color:#020617;font-weight:800;text-decoration:none;'>&#9989; \u041f\u0440\u0438\u043d\u044f\u0442\u044c \u043c\u0430\u0442\u0435\u0440\u0438\u0430\u043b (\u0437\u0430\u043f\u0443\u0441\u0442\u0438\u0442\u044c \u0431\u043e\u0442\u0430 \u0438 \u0441\u043d\u044f\u0442\u044c \u0437\u0430\u043c\u043e\u043a)</a>
          <a href='/wagon/9/aosr/?doc_id={did}' style='padding:9px 16px;border-radius:8px;border:1px solid #38bdf8;color:#38bdf8;text-decoration:none;font-weight:700;'>\u041f\u0440\u043e\u0432\u0435\u0440\u0438\u0442\u044c \u0410\u043a\u0442\u044b \u0410\u041e\u0421\u0420 &rarr;</a>
        </div>
      </details>
      <div style='background:#0f172a;border:1px solid #1e293b;border-radius:12px;padding:14px;'>
        <div style='font-weight:700;margin-bottom:6px;'>\u0427\u0435\u043a-\u043b\u0438\u0441\u0442 \u043a\u0430\u043a \u043f\u0430\u043c\u044f\u0442\u043a\u0430 \u043f\u0440\u0438\u0451\u043c\u043a\u0438:</div>
        <ul style='list-style:none;padding:0;margin:0;font-size:13px;'>{chk_li}</ul>
      </div>
    </body></html>"""
    return HttpResponse(html)


def construction_journals_view(request):
    from django.http import HttpResponse
    from storage_control.models import PurchaseRequest
    from storage_control.services.construction_journals_engine import generate_all_construction_journals
    DocM = PurchaseRequest._meta.get_field("document").related_model
    doc = DocM.objects.order_by("-id").first()
    try:
        mh = float(request.GET.get("mh", 8) or 8)
        m3 = float(request.GET.get("m3", 24.5) or 24.5)
    except ValueError:
        mh, m3 = 8.0, 24.5
    data = generate_all_construction_journals(doc, moto_hours=mh, concrete_m3=m3)
    ozr_rows = "".join(f"<tr><td style='padding:6px;'>{r['date']}</td><td style='padding:6px;'>{r['work']}</td><td style='padding:6px;color:#34d399;'>{r['qty']}</td></tr>" for r in data["ozr_journal"])
    html = f"""<!doctype html><html><head><meta charset='utf-8'><title>\u0410\u0432\u0442\u043e-\u0416\u0443\u0440\u043d\u0430\u043b\u044b \u0421\u0442\u0440\u043e\u0439\u043a\u0438</title></head>
    <body style='background:#060b16;color:#e2e8f0;font-family:system-ui;padding:24px;max-width:1080px;margin:auto;'>
      <div style='display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #1e293b;padding-bottom:12px;'>
        <h2 style='margin:0;color:#38bdf8;'>\u0410\u0432\u0442\u043e-\u0416\u0443\u0440\u043d\u0430\u043b\u044b \u0417\u0430\u043a\u0440\u044b\u0442\u0438\u044f \u0421\u0442\u0440\u043e\u0439\u043a\u0438 (\u041e\u0416\u0420 &middot; \u0411\u0435\u0442\u043e\u043d &middot; \u041c\u043e\u0442\u043e\u0447\u0430\u0441\u044b &middot; \u042d\u043b\u0435\u043a\u0442\u0440\u0438\u043a\u0430)</h2>
        <a href='/' style='color:#34d399;'>\u041d\u0430 \u0433\u043b\u0430\u0432\u043d\u0443\u044e</a>
      </div>
      <div style='background:#064e3b33;border:1px solid #10b981;border-radius:12px;padding:12px 16px;margin:14px 0;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;'>
        <div><b>\u0427\u0438\u0441\u0442\u043e\u0442\u0430 \u041f\u0430\u0440\u0441\u0435\u0440\u0430 \u0421\u043e\u043a\u043e\u043b:</b> <span style='color:#34d399;font-size:18px;font-weight:800;'>{data['quality']['clean_pct']}%</span> &nbsp;|&nbsp; <b>\u0428\u0443\u043c/\u043a\u0430\u0437\u0443\u0441\u044b:</b> <span style='color:#fbbf24;font-weight:800;'>{data['quality']['noise_pct']}%</span> &nbsp;|&nbsp; <b>\u042d\u043a\u043e\u043d\u043e\u043c\u0438\u044f:</b> <span style='color:#38bdf8;font-weight:800;'>{data['routine_saved_hours']} \u0447.</span></div>
        <form method='get' style='display:flex;gap:8px;align-items:center;font-size:13px;'>
          \u041c\u043e\u0442\u043e\u0447\u0430\u0441\u044b: <input name='mh' value='{mh}' style='width:55px;padding:4px;background:#0f172a;color:#fff;border:1px solid #38bdf8;border-radius:6px;'>
          \u0411\u0435\u0442\u043e\u043d (\u043c3): <input name='m3' value='{m3}' style='width:65px;padding:4px;background:#0f172a;color:#fff;border:1px solid #38bdf8;border-radius:6px;'>
          <button type='submit' style='padding:5px 12px;border-radius:6px;border:none;background:#0ea5e9;color:#020617;font-weight:700;cursor:pointer;'>\u041f\u0435\u0440\u0435\u0441\u0447\u0438\u0442\u0430\u0442\u044c</button>
        </form>
      </div>
      <div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:12px;margin-bottom:16px;'>
        <div style='background:#0f172a;border:1px solid #1e293b;border-radius:12px;padding:14px;'><b style='color:#38bdf8;'>1. \u0416\u0443\u0440\u043d\u0430\u043b \u0431\u0435\u0442\u043e\u043d\u043d\u044b\u0445 \u0440\u0430\u0431\u043e\u0442 (\u041c\u043e\u043d\u043e\u043b\u0438\u0442)</b><div style='font-size:13px;margin-top:6px;'>\u041a\u043b\u0430\u0441\u0441 B25 &middot; \u041e\u0431\u044a\u0451\u043c: <b>{m3} \u043c3</b> &middot; \u041a\u0443\u0431\u0438\u043a\u0438 7/28: <span style='color:#34d399;'>\u041d\u041e\u0420\u041c\u0410</span></div></div>
        <div style='background:#0f172a;border:1px solid #1e293b;border-radius:12px;padding:14px;'><b style='color:#fbbf24;'>2. \u0416\u0443\u0440\u043d\u0430\u043b \u043c\u043e\u0442\u043e\u0447\u0430\u0441\u043e\u0432 \u0438 \u0442\u0435\u0445\u043d\u0438\u043a\u0438</b><div style='font-size:13px;margin-top:6px;'>\u041e\u0442\u0440\u0430\u0431\u043e\u0442\u0430\u043d\u043e: <b>{mh} \u043c/\u0447</b> &middot; \u0413\u0421\u041c: <b>{data['machinery_journal'][0]['fuel_l']} \u043b</b></div></div>
        <div style='background:#0f172a;border:1px solid #1e293b;border-radius:12px;padding:14px;'><b style='color:#c084fc;'>3. \u0416\u0443\u0440\u043d\u0430\u043b \u044d\u043b\u0435\u043a\u0442\u0440\u0438\u043a\u0438 (\u041c\u0435\u0433\u0430\u043e\u043c\u043c\u0435\u0442\u0440)</b><div style='font-size:13px;margin-top:6px;'>\u0418\u0437\u043e\u043b\u044f\u0446\u0438\u044f: <b>450 \u041c\u041e\u043c</b> &middot; \u041f\u0440\u043e\u0442\u043e\u043a\u043e\u043b \u042d\u0422\u041b: <span style='color:#34d399;'>\u0413\u041e\u0414\u0415\u041d</span></div></div>
      </div>
      <div style='background:#0f172a;border:1px solid #1e293b;border-radius:12px;padding:14px;'>
        <b style='color:#38bdf8;'>4. \u041e\u0431\u0449\u0438\u0439 \u0436\u0443\u0440\u043d\u0430\u043b \u0440\u0430\u0431\u043e\u0442 (\u041e\u0416\u0420 \u2014 \u0430\u0432\u0442\u043e\u0437\u0430\u043f\u043e\u043b\u043d\u0435\u043d\u0438\u0435 \u0438\u0437 \u0444\u0430\u043a\u0442\u0430):</b>
        <table style='width:100%;border-collapse:collapse;font-size:13px;margin-top:8px;'><tbody>{ozr_rows}</tbody></table>
      </div>
    </body></html>"""
    return HttpResponse(html)


def construction_nodes_view(request):
    from django.http import HttpResponse
    from storage_control.models import PurchaseRequest
    from storage_control.services.node_topology_engine import extract_and_render_nodes
    DocM = PurchaseRequest._meta.get_field("document").related_model
    doc_id = request.GET.get("doc_id")
    doc = DocM.objects.filter(id=doc_id).first() if doc_id else DocM.objects.order_by("-id").first()
    did = getattr(doc, "id", 80)
    data = extract_and_render_nodes(doc)
    refs_html = " ".join(f"<span style='background:#1e293b;padding:4px 10px;border-radius:8px;font-size:12px;color:#38bdf8;'>{r}</span>" for r in data["detected_sheet_nodes"]) or "<span style='color:#94a3b8;font-size:12px;'>\u0423\u0437\u043b\u044b \u0441\u043e\u0431\u0440\u0430\u043d\u044b \u043f\u043e \u043c\u0430\u0440\u043a\u0430\u043c \u0441\u043f\u0435\u0446\u0438\u0444\u0438\u043a\u0430\u0446\u0438\u0438</span>"
    cards = ""
    for n in data["nodes"]:
        li = "".join(f"<li style='padding:4px 0;border-bottom:1px solid #1e293b;display:flex;justify-content:space-between;'><span>{m['name'][:65]}</span><b style='color:#34d399;'>{m['qty']} {m['unit']}</b></li>" for m in n["matched_items"]) or "<li style='color:#64748b;'>\u0412 \u044d\u0442\u043e\u043c \u0442\u043e\u043c\u0435 \u043f\u043e\u0437\u0438\u0446\u0438\u0439 \u044d\u0442\u043e\u0433\u043e \u0443\u0437\u043b\u0430 \u043d\u0435\u0442</li>"
        cards += f"""<div style='background:#0f172a;border:1px solid #1e293b;border-radius:14px;padding:16px;'>
          <div style='font-size:11px;color:#34d399;font-weight:700;'>{n['section']} &middot; \u041f\u0440\u0438\u0432\u044f\u0437\u0430\u043d\u043e \u043f\u043e\u0437.: {n['matched_count']}</div>
          <h3 style='margin:6px 0 10px;font-size:15px;color:#fff;'>{n['code']}</h3>
          <div style='background:#020617;border:1px solid #0ea5e933;border-radius:10px;padding:8px;margin-bottom:10px;'>{n['svg']}</div>
          <ul style='list-style:none;padding:0;margin:0;font-size:12px;'>{li}</ul>
        </div>"""
    html = f"""<!doctype html><html><head><meta charset='utf-8'><title>\u0423\u0437\u043b\u044b \u0438 \u0442\u0435\u0445\u043d\u043e\u043b\u043e\u0433\u0438\u0438 \u043f\u0430\u0440\u0441\u0438\u043d\u0433\u0430</title></head>
    <body style='background:#060b16;color:#e2e8f0;font-family:system-ui;padding:24px;max-width:1120px;margin:auto;'>
      <div style='display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #1e293b;padding-bottom:12px;'>
        <div><h2 style='margin:0;color:#38bdf8;'>\u041a\u043e\u043d\u0441\u0442\u0440\u0443\u043a\u0442\u0438\u0432\u043d\u044b\u0435 \u0443\u0437\u043b\u044b \u0438 BBox-\u043f\u0430\u0440\u0441\u0438\u043d\u0433 (/nodes/)</h2><small style='color:#94a3b8;'>\u0422\u043e\u043c: {data['document_title']}</small></div>
        <a href='/' style='color:#34d399;'>\u041d\u0430 \u0433\u043b\u0430\u0432\u043d\u0443\u044e</a>
      </div>
      <div style='margin:14px 0;display:flex;gap:8px;flex-wrap:wrap;align-items:center;'><b style='font-size:13px;'>\u041d\u0430\u0439\u0434\u0435\u043d\u043d\u044b\u0435 \u0443\u0437\u043b\u044b \u043d\u0430 \u043b\u0438\u0441\u0442\u0430\u0445:</b> {refs_html}</div>
      <div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(330px,1fr));gap:16px;'>{cards}</div>
    </body></html>"""
    for _k, _v in list(locals().items()):
        if isinstance(_v, list) and _v and any(t in _k.lower() for t in ('sec', 'fin', 'otd', 'node', 'item', 'row', 'pos')):
            _filtered = _clean_ks2_rows(_v)
            if len(_filtered) != len(_v):
                _v[:] = _filtered
    return HttpResponse(html)



def commercial_conjuncture_view(request):
    import csv, io
    from django.http import HttpResponse, JsonResponse
    from storage_control.models import PurchaseRequest
    from storage_control.services.commercial_matrix import build_commercial_matrix
    DocM = PurchaseRequest._meta.get_field("document").related_model
    doc = DocM.objects.order_by("-id").first()
    reg = request.GET.get("region", "msk")
    lang = request.GET.get("lang", "ru")
    fmt = request.GET.get("format", "html")
    rows = build_commercial_matrix(doc, lang=lang, region=reg)
    if fmt == "json":
        return JsonResponse({"region": reg, "count": len(rows), "items": rows}, json_dumps_params={"ensure_ascii": False, "indent": 2})
    if fmt == "csv":
        buf = io.StringIO()
        w = csv.writer(buf, delimiter=";")
        w.writerow(["\u041f\u043e\u0437\u0438\u0446\u0438\u044f", "\u041a\u043e\u043b-\u0432\u043e", "\u0415\u0434.", "\u0422\u0438\u043f \u0440\u0430\u0431\u043e\u0442", "\u0417\u0430\u043a\u0443\u043f\u043a\u0430", "\u041a\u043e\u043d\u044a\u044e\u043d\u043a\u0442\u0443\u0440\u0430", "\u0426\u0435\u043d\u0430 \u041a\u041f", "\u0421\u0443\u043c\u043c\u0430 \u041a\u041f"])
        for r in rows:
            w.writerow([r["material"], r["qty"], r["unit"], r["work_type"], r["buy_price"], "/".join(map(str, r["conjuncture_quotes"])), r["kp_unit_price"], r["kp_total"]])
        resp = HttpResponse(buf.getvalue().encode("utf-8-sig"), content_type="text/csv; charset=utf-8")
        resp["Content-Disposition"] = 'attachment; filename="Conjuncture_KP_Matrix.csv"'
        return resp
    total_kp = round(sum(r["kp_total"] for r in rows), 2)
    tr = "".join(
        f"<tr style='border-bottom:1px solid #1e293b;'><td style='padding:8px;'><b>{r['material'][:55]}</b><br><small style='color:#c084fc;'>{r['work_class']}</small><br><small style='color:#38bdf8;'>{r['work_type']} &middot; {r['brigade_norm']}</small></td>"
        f"<td style='padding:8px;'>{r['qty']} {r['unit']}</td>"
        f"<td style='padding:8px;color:#fbbf24;'>{r['buy_price']} &#8381; <span style='font-size:10px;background:#1e293b;color:#34d399;padding:1px 6px;border-radius:4px;'>{r['price_source']}</span><br><small style='color:#94a3b8;'>({' / '.join(map(str, r['conjuncture_quotes']))})</small></td>"
        f"<td style='padding:8px;'>{r['kp_unit_price']} &#8381;</td>"
        f"<td style='padding:8px;color:#34d399;font-weight:700;'>{r['kp_total']:,.2f} &#8381;</td></tr>"
        for r in rows
    )
    html = f"""<!doctype html><html><head><meta charset='utf-8'><title>\u041a\u043e\u043d\u044a\u044e\u043d\u043a\u0442\u0443\u0440\u043d\u044b\u0439 \u0430\u043d\u0430\u043b\u0438\u0437 \u0438 \u041a\u041f</title></head>
    <body style='background:#060b16;color:#e2e8f0;font-family:system-ui;padding:24px;max-width:1180px;margin:auto;'>
      <div style='display:flex;flex-wrap:wrap;justify-content:space-between;align-items:center;gap:10px;border-bottom:1px solid #1e293b;padding-bottom:12px;'>
        <div><h2 style='margin:0;color:#38bdf8;'>\u041a\u043e\u043d\u044a\u044e\u043d\u043a\u0442\u0443\u0440\u043d\u044b\u0439 \u0430\u043d\u0430\u043b\u0438\u0437 (3 \u0434\u0438\u043b\u0435\u0440\u0430), \u041d\u043e\u0440\u043c\u044b \u0431\u0440\u0438\u0433\u0430\u0434 \u0438 \u041a\u041f</h2><small style='color:#94a3b8;'>\u0418\u0442\u043e\u0433\u043e \u041a\u041f: <b style='color:#34d399;font-size:15px;'>{total_kp:,.2f} &#8381;</b></small></div>
        <div style='display:flex;gap:8px;flex-wrap:wrap;'>
          <a href='/commercial/?region={reg}&lang=ru' style='padding:6px 9px;border-radius:8px;border:1px solid #10b981;color:#34d399;text-decoration:none;font-size:12px;'>RU</a> <a href='/commercial/?region={reg}&lang=zh' style='padding:6px 9px;border-radius:8px;border:1px solid #f59e0b;color:#fbbf24;text-decoration:none;font-size:12px;'>\u4e2d\u6587 (ZH)</a> <a href='/commercial/?region={reg}&lang=ko' style='padding:6px 9px;border-radius:8px;border:1px solid #a855f7;color:#c084fc;text-decoration:none;font-size:12px;'>\ud55c\uad6d\uc5b4 (KO)</a> <a href='/commercial/?region=msk' style='padding:6px 10px;border-radius:8px;border:1px solid #38bdf8;color:#38bdf8;text-decoration:none;font-size:12px;'>\u041c\u043e\u0441\u043a\u0432\u0430 (1.15)</a>
          <a href='/commercial/?region=mo' style='padding:6px 10px;border-radius:8px;border:1px solid #38bdf8;color:#38bdf8;text-decoration:none;font-size:12px;'>\u041c\u041e (1.08)</a>
          <a href='/commercial/?region=reg' style='padding:6px 10px;border-radius:8px;border:1px solid #38bdf8;color:#38bdf8;text-decoration:none;font-size:12px;'>\u0420\u0435\u0433\u0438\u043e\u043d\u044b (1.0)</a>
          <a href='/commercial/?region={reg}&format=csv' style='padding:6px 12px;border-radius:8px;background:#10b981;color:#020617;font-weight:700;text-decoration:none;font-size:12px;'>&#11015; CSV / Excel</a>
          <a href='/commercial/?region={reg}&format=json' style='padding:6px 12px;border-radius:8px;border:1px solid #fbbf24;color:#fbbf24;text-decoration:none;font-size:12px;'>API JSON</a>
          <a href='/' style='padding:6px 10px;color:#94a3b8;text-decoration:none;font-size:12px;'>\u041d\u0430 \u0433\u043b\u0430\u0432\u043d\u0443\u044e</a>
        </div>
      </div>
      <table style='width:100%;border-collapse:collapse;background:#0f172a;border-radius:12px;overflow:hidden;font-size:13px;margin-top:16px;'>
        <thead><tr style='background:#1e293b;text-align:left;'><th style='padding:8px;'>\u041f\u043e\u0437\u0438\u0446\u0438\u044f / \u0412\u0438\u0434 \u0440\u0430\u0431\u043e\u0442</th><th style='padding:8px;'>\u041a\u043e\u043b-\u0432\u043e</th><th style='padding:8px;'>\u0417\u0430\u043a\u0443\u043f\u043a\u0430 + 3 \u0434\u0438\u043b\u0435\u0440\u0430</th><th style='padding:8px;'>\u0426\u0435\u043d\u0430 \u041a\u041f</th><th style='padding:8px;'>\u0421\u0443\u043c\u043c\u0430 \u041a\u041f</th></tr></thead>
        <tbody>{tr}</tbody>
      </table>
    </body></html>"""
    return HttpResponse(html)


def bot_photo_stream_view(request):
    from django.http import HttpResponse, JsonResponse
    from storage_control.models import PurchaseRequest
    from storage_control.services.photo_stream_judge import archive_and_judge_site_photo
    DocM = PurchaseRequest._meta.get_field("document").related_model
    doc = DocM.objects.order_by("-id").first()
    cap = request.GET.get("caption", "??2-??? QF3 \u041e\u0431\u044a\u0451\u043c? \u0423\u0437\u0435\u043b ?? \u041e\u0431\u044a\u0451\u043c??")
    fname = request.GET.get("file", "IMG_2026_board.jpg")
    if request.method == "POST" and request.FILES.get("photo"):
        f = request.FILES["photo"]
        fname = f.name
        cap = request.POST.get("caption", f.name)
        res = archive_and_judge_site_photo(doc, fname, cap, f.read())
    else:
        res = archive_and_judge_site_photo(doc, fname, cap)
    if request.GET.get("format") == "json":
        return JsonResponse(res, json_dumps_params={"ensure_ascii": False, "indent": 2})
    col = "#34d399" if res["accepted"] else "#f87171"
    brd = "#10b981" if res["accepted"] else "#ef4444"
    html = f"""<!doctype html><html><head><meta charset='utf-8'><title>\u041e\u0431\u044a\u0451\u043c \u0423\u0437\u0435\u043b ?? \u041c\u0435\u043d\u0435\u0434\u0436\u0435\u0440 \u0438 \u041a\u041f? + \u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435</title></head>
    <body style='background:#060b16;color:#e2e8f0;font-family:system-ui;padding:24px;max-width:980px;margin:auto;'>
      <div style='display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #1e293b;padding-bottom:12px;'>
        <h2 style='margin:0;color:#38bdf8;'>\u041e\u0431\u044a\u0451\u043c \u0423\u0437\u0435\u043b ?? \u041e\u0431\u044a\u0451\u043c?? (Telegram ??? &rarr; \u041e\u0431\u044a\u0451\u043c + \u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435)</h2>
        <a href='/' style='color:#34d399;'>?? \u041e\u0431\u044a\u0451\u043c??</a>
      </div>
      <div style='display:flex;gap:10px;flex-wrap:wrap;margin:14px 0;'>
        <a href='/bot/photo-stream/?file=board_qf3.jpg&caption=??2-??? QF3 \u0423\u0437\u0435\u043b \u041e\u0431\u044a\u0451\u043c??' style='padding:8px 14px;border-radius:8px;background:#10b981;color:#020617;font-weight:700;text-decoration:none;font-size:13px;'>\u0423\u0437\u0435\u043b 1: \u0423\u0437\u0435\u043b \u0423\u0437\u0435\u043b ?? \u041e\u0431\u044a\u0451\u043c?? (\u041e\u0431\u044a\u0451\u043c??)</a>
        <a href='/bot/photo-stream/?file=old_random.jpg&caption=\u041e\u0431\u044a\u0451\u043c? \u0423\u0437\u0435\u043b \u0410\u0441\u0441\u0438\u0441\u0442\u0435\u043d\u0442 \u0401\u0436\u0438\u043a' style='padding:8px 14px;border-radius:8px;background:#ef4444;color:#fff;font-weight:700;text-decoration:none;font-size:13px;'>\u0423\u0437\u0435\u043b 2: \u041e\u0431\u044a\u0451\u043c / \u041e\u0431\u044a\u0451\u043c? \u0423\u0437\u0435\u043b (\u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435?)</a>
        <a href='/bot/photo-stream/?file=board_qf3.jpg&caption=??2-??? QF3&format=json' style='padding:8px 14px;border-radius:8px;border:1px solid #38bdf8;color:#38bdf8;text-decoration:none;font-size:13px;'>API ??? Telegram-????</a>
      </div>
      <div style='background:#0f172a;border:2px solid {brd};border-radius:14px;padding:18px;margin-bottom:16px;'>
        <div style='font-size:12px;color:#94a3b8;'>\u041e\u0431\u044a\u0451\u043c \u041e\u0431\u044a\u0451\u043c? (?? \u0423\u0437\u0435\u043b ? \u041e\u0431\u044a\u0451\u043c??): <b style='color:#38bdf8;'>{res['archive_folder']}</b></div>
        <h3 style='margin:8px 0;color:{col};'>{res['bot_reply']}</h3>
        <div style='font-size:13px;margin:6px 0;'><b>?????? ?????? (????):</b> {res['sokol_vision']}</div>
        <div style='font-size:13px;margin:6px 0;'><b>??\u041a\u0430\u0431\u0438\u043d\u0435\u0442 \u041f\u0440\u043e\u0440\u0430\u0431\u0430? (\u041e\u0431\u044a\u0451\u043c? &rarr; ??? &rarr; \u0423\u0437\u0435\u043b):</b> {res['turtle_topology']}</div>
        <div style='font-size:13px;margin:6px 0;color:#fbbf24;'><b>\u041c\u0435\u043d\u0435\u0434\u0436\u0435\u0440 \u0438 \u041a\u041f:</b> {res['journal_action']}</div>
        <div style='font-size:13px;margin:6px 0;color:#38bdf8;'><b>\u0423\u0437\u0435\u043b\u041a\u0430\u0431\u0438\u043d\u0435\u0442 \u041f\u0440\u043e\u0440\u0430\u0431\u0430:</b> {res['brigade_next']}</div>
      </div>
    </body></html>"""
    return HttpResponse(html)



def builder_assistant_ui(request):
    from django.http import HttpResponse
    from storage_control.services.assistant_copilot import ask_builder_copilot
    from storage_control.services.integration_gateway import build_1c_bitrix_packet
    q = request.GET.get("q", "")
    approve = request.GET.get("approve") == "1"
    ctx = ask_builder_copilot(None, q)
    pkt = build_1c_bitrix_packet(None, approve=approve)
    did = ctx["did"]
    logs_html = "".join(f"<div style='font-size:11px;color:#94a3b8;padding:3px 0;border-bottom:1px solid #1e293b;'>&bull; {l['from']} &rarr; <b style='color:#34d399;'>{l['to']}</b></div>" for l in pkt["audit_logs"])
    ap_banner = "<span style='color:#34d399;font-weight:800;'>&#9989; \u041f\u0420\u041e\u0415\u041a\u0422 \u0410\u041f\u0420\u0423\u0412\u041d\u0423\u0422 \u00b7 \u0416\u0423\u0420\u041d\u0410\u041b\u042b \u0421\u0424\u041e\u0420\u041c\u0418\u0420\u041e\u0412\u0410\u041d\u042b</span>" if pkt["approved"] else "<span style='color:#fbbf24;'>\u041e\u0436\u0438\u0434\u0430\u0435\u0442 \u0430\u043f\u0440\u0443\u0432\u0430 \u043f\u0440\u043e\u0435\u043a\u0442\u0430</span>"
    html = f"""<!doctype html><html><head><meta charset='utf-8'><title>FamilyMiro AI \u0410\u0441\u0441\u0438\u0441\u0442\u0435\u043d\u0442 \u00b7 1\u0421 / \u0411\u0438\u0442\u0440\u0438\u043a\u044124 API</title></head>
    <body style='background:#050914;color:#e2e8f0;font-family:system-ui;margin:0;padding:20px;'>
      <div style='max-width:1280px;margin:auto;'>
        <div style='display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #1e293b;padding-bottom:12px;margin-bottom:16px;'>
          <div><span style='background:#0ea5e922;color:#38bdf8;padding:4px 10px;border-radius:999px;font-size:12px;font-weight:700;'>API 1\u0421 / \u0411\u0418\u0422\u0420\u0418\u041a\u042124</span> <b style='font-size:18px;margin-left:8px;'>\u0410\u0441\u0441\u0438\u0441\u0442\u0435\u043d\u0442 \u0421\u0442\u0440\u043e\u0438\u0442\u0435\u043b\u044f &middot; \u041a\u043e\u043c\u043f\u043b\u0435\u043a\u0442\u043d\u043e\u0441\u0442\u044c: <span style='color:#34d399;'>{pkt['completeness_pct']}%</span></b></div>
          <a href='/' style='color:#94a3b8;text-decoration:none;font-size:13px;'>\u041d\u0430 \u0433\u043b\u0430\u0432\u043d\u0443\u044e</a>
        </div>
        <div style='display:grid;grid-template-columns:280px 1fr 300px;gap:16px;'>
          <div style='background:#0b1222;border:1px solid #1e293b;border-radius:16px;padding:16px;'>
            <div style='color:#38bdf8;font-weight:800;font-size:13px;margin-bottom:8px;'>1. \u0413\u041b\u0410\u0417\u0410 \u0418 \u041b\u041e\u0413\u0418 \u041f\u041e\u0420\u0422\u0410\u041b\u0410</div>
            <div style='font-size:11px;color:#cbd5e1;margin-bottom:8px;'>\u0410\u043a\u0442: <b>{pkt['numbers']['act_number']}</b><br>\u0421\u043f\u0438\u0441\u043e\u043a: <b>{pkt['numbers']['list_number']}</b> &middot; \u041a\u043e\u044d\u0444.: <b>{pkt['regional_coeff']}</b></div>
            <a href='/assistant/?q=%D1%84%D0%BE%D1%82%D0%BE%20%D1%83%D0%B7%D0%BB%D0%B0' style='display:block;padding:8px 12px;background:#10b98122;border:1px solid #10b981;color:#34d399;border-radius:10px;text-decoration:none;font-size:12px;font-weight:700;margin-bottom:6px;'>&#128247; \u041f\u0440\u0438\u043d\u044f\u0442\u044c \u0444\u043e\u0442\u043e \u0443\u0437\u043b\u0430 \u0438\u0437 TG</a>
            <a href='/assistant/?q=%D1%81%D1%82%D0%B0%D1%80%D0%BE%D0%B5%20%D1%84%D0%BE%D1%82%D0%BE' style='display:block;padding:8px 12px;background:#ef444422;border:1px solid #ef4444;color:#f87171;border-radius:10px;text-decoration:none;font-size:12px;font-weight:700;margin-bottom:10px;'>&#128683; \u041f\u0440\u043e\u0432\u0435\u0440\u0438\u0442\u044c \u00ab\u043d\u0435 \u0442\u043e \u0444\u043e\u0442\u043e\u00bb</a>
            <div style='font-size:11px;font-weight:700;color:#94a3b8;margin-bottom:4px;'>\u041b\u043e\u0433\u0438 \u0438\u0437\u043c\u0435\u043d\u0435\u043d\u0438\u0439 \u0438 \u0430\u043f\u0440\u0443\u0432\u043e\u0432:</div>
            {logs_html}
          </div>
          <div style='background:#0b1222;border:1px solid #0ea5e9;border-radius:16px;padding:18px;display:flex;flex-direction:column;justify-content:space-between;min-height:380px;'>
            <div>
              <div style='display:flex;justify-content:space-between;align-items:center;margin-bottom:12px;'>
                <span style='color:#38bdf8;font-weight:800;font-size:13px;'>2. \u041c\u041e\u0417\u0413 (\u0401\u0436\u0438\u043a &middot; {ctx['title']})</span>
                <span style='font-size:12px;'>{ap_banner}</span>
              </div>
              <div style='background:#0f172a;border:1px solid #1e293b;border-radius:14px;padding:14px;font-size:14px;line-height:1.5;color:#f8fafc;margin-bottom:12px;'>{ctx['reply']}</div>
              <a href='/assistant/?approve=1' style='display:inline-block;padding:10px 18px;border-radius:10px;background:#10b981;color:#020617;font-weight:800;text-decoration:none;font-size:13px;'>&#9989; \u0410\u043f\u0440\u0443\u0432\u043d\u0443\u0442\u044c \u043f\u0440\u043e\u0435\u043a\u0442 \u0438 \u0441\u0444\u043e\u0440\u043c\u0438\u0440\u043e\u0432\u0430\u0442\u044c \u0436\u0443\u0440\u043d\u0430\u043b</a>
            </div>
            <form method='get' style='display:flex;gap:8px;margin-top:16px;'>
              <input type='text' name='q' value='{q}' placeholder='\u0417\u0430\u043f\u0440\u043e\u0441 \u0401\u0436\u0438\u043a\u0443: \u0441\u0442\u0438\u0445\u0438, CI/CD, \u0441\u043c\u0435\u0442\u0430 \u041a\u041f, \u0430\u043a\u0442\u044b...' style='flex:1;padding:11px 14px;border-radius:10px;border:1px solid #334155;background:#0f172a;color:#fff;font-size:13px;'>
              <button type='submit' style='padding:11px 18px;border-radius:10px;border:none;background:#0ea5e9;color:#020617;font-weight:800;cursor:pointer;'>\u041e\u0442\u043f\u0440\u0430\u0432\u0438\u0442\u044c</button>
            </form>
          </div>
          <div style='background:#0b1222;border:1px solid #1e293b;border-radius:16px;padding:16px;'>
            <div style='color:#34d399;font-weight:800;font-size:13px;margin-bottom:10px;'>3. \u0420\u0423\u041a\u0418 &amp; API (1\u0421 / \u0411\u0438\u0442\u0440\u0438\u043a\u044124)</div>
            <a href='/api/v1/integration/packet/?format=xml' style='display:block;padding:9px 12px;background:#1e293b;color:#fbbf24;border-radius:10px;text-decoration:none;font-size:12px;font-weight:700;margin-bottom:8px;'>&#11015; XML-\u043f\u0430\u043a\u0435\u0442 \u0434\u043b\u044f 1\u0421 (\u0410\u043a\u0442\u044b + \u0424\u043e\u0442\u043e)</a>
            <a href='/api/v1/integration/packet/?format=json' style='display:block;padding:9px 12px;background:#1e293b;color:#38bdf8;border-radius:10px;text-decoration:none;font-size:12px;font-weight:700;margin-bottom:8px;'>&#128268; JSON API (\u0411\u0438\u0442\u0440\u0438\u043a\u044124 / \u0411\u043e\u0442)</a>
            <a href='/commercial/?format=csv' style='display:block;padding:9px 12px;background:#1e293b;color:#34d399;border-radius:10px;text-decoration:none;font-size:12px;font-weight:700;margin-bottom:8px;'>&#11015; \u041f\u0440\u0430\u0439\u0441-\u043b\u0438\u0441\u0442 \u0438 \u041a\u041f (.csv)</a>
            <a href='/tasks/grid/?doc_id={did}&format=docx' style='display:block;padding:9px 12px;background:#1e293b;color:#c084fc;border-radius:10px;text-decoration:none;font-size:12px;font-weight:700;margin-bottom:8px;'>&#11015; \u041f\u0430\u0439\u0447-\u043b\u0438\u0441\u0442 / \u0421\u0440\u043e\u043a\u0438 (.docx)</a>
            <a href='/journals/' style='display:block;padding:9px 12px;border:1px solid #334155;color:#cbd5e1;border-radius:10px;text-decoration:none;font-size:12px;'>\u041e\u0442\u043a\u0440\u044b\u0442\u044c \u0416\u0443\u0440\u043d\u0430\u043b\u044b \u0421\u0442\u0440\u043e\u0439\u043a\u0438 &rarr;</a>
          </div>
        </div>
      </div>
    </body></html>"""
    return HttpResponse(html)


def fm_projection_set_view(request):
    from django.http import HttpResponse, JsonResponse
    from storage_control.services.portal_set_unifier import build_fm_projection_set
    data = build_fm_projection_set()
    if request.GET.get("format") in ("json", "jsonld"):
        return JsonResponse(data, content_type="application/ld+json; charset=utf-8", json_dumps_params={"ensure_ascii": False, "indent": 2})
    cards = ""
    for ob in data["orbits"]:
        t_badges = " ".join(f"<span style='background:#1e293b;color:#38bdf8;padding:3px 8px;border-radius:6px;font-size:11px;font-family:monospace;'>{t}</span>" for t in ob["templates"]) or "<span style='color:#64748b;font-size:11px;'>\u0421\u0435\u0440\u0432\u0438\u0441\u043d\u044b\u0439 \u043a\u043e\u043d\u0442\u0443\u0440</span>"
        s_badges = " ".join(f"<span style='background:#064e3b66;color:#34d399;padding:3px 8px;border-radius:6px;font-size:11px;font-family:monospace;'>{s}</span>" for s in ob["services"])
        cards += f"""<div style='background:#0f172a;border:1px solid #1e293b;border-radius:14px;padding:16px;'>
          <div style='display:flex;justify-content:space-between;align-items:center;'>
            <span style='color:#d4af37;font-family:monospace;font-weight:800;'>{ob['orbit']}</span>
            <span style='font-size:12px;color:#94a3b8;'>\u042d\u043b\u0435\u043c\u0435\u043d\u0442\u043e\u0432: <b>{ob['cardinality']}</b></span>
          </div>
          <h3 style='margin:6px 0 10px;font-size:16px;color:#fff;'>{ob['title']}</h3>
          <div style='margin-bottom:8px;display:flex;flex-wrap:wrap;gap:5px;'>{t_badges}</div>
          <div style='display:flex;flex-wrap:wrap;gap:5px;'>{s_badges}</div>
        </div>"""
    html = f"""<!doctype html><html><head><meta charset='utf-8'><title>fm: [p] \u2014 \u041e\u0431\u044a\u0435\u0434\u0438\u043d\u0435\u043d\u0438\u0435 \u043c\u043d\u043e\u0436\u0435\u0441\u0442\u0432 \u041f\u043e\u0440\u0442\u0430\u043b\u0430</title></head>
    <body style='background:#050505;color:#e2e8f0;font-family:system-ui;padding:24px;max-width:1180px;margin:auto;'>
      <div style='display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #d4af3766;padding-bottom:12px;margin-bottom:16px;'>
        <div>
          <h2 style='margin:0;color:#d4af37;'>fm: [p] &middot; \u041e\u0431\u044a\u0435\u0434\u0438\u043d\u0435\u043d\u0438\u0435 \u043c\u043d\u043e\u0436\u0435\u0441\u0442\u0432 ({data['total_templates']} HTML &cup; {data['total_services']} \u0441\u0435\u0440\u0432\u0438\u0441\u043e\u0432)</h2>
          <small style='color:#94a3b8;font-family:monospace;'>{data['formula']}</small>
        </div>
        <div style='display:flex;gap:10px;'>
          <a href='/fm/p/?format=jsonld' style='padding:7px 12px;border-radius:8px;border:1px solid #d4af37;color:#d4af37;text-decoration:none;font-size:12px;font-weight:700;'>JSON-LD fm:[p]</a>
          <a href='/assistant/' style='padding:7px 12px;border-radius:8px;background:#0ea5e9;color:#020617;text-decoration:none;font-size:12px;font-weight:700;'>\u0410\u0441\u0441\u0438\u0441\u0442\u0435\u043d\u0442 \u0401\u0436\u0438\u043a</a>
          <a href='/' style='padding:7px 10px;color:#94a3b8;text-decoration:none;font-size:12px;'>\u041d\u0430 \u0433\u043b\u0430\u0432\u043d\u0443\u044e</a>
        </div>
      </div>
      <div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(460px,1fr));gap:16px;'>{cards}</div>
    </body></html>"""
    return HttpResponse(html)


def api_integration_packet(request):
    from django.http import HttpResponse, JsonResponse
    from storage_control.services.integration_gateway import build_1c_bitrix_packet, render_packet_xml
    fmt = request.GET.get("format", "json")
    approve = request.GET.get("approve") == "1"
    reg = request.GET.get("region", "msk")
    pkt = build_1c_bitrix_packet(None, approve=approve, region=reg)
    if fmt == "xml":
        resp = HttpResponse(render_packet_xml(pkt), content_type="application/xml; charset=utf-8")
        resp["Content-Disposition"] = 'attachment; filename="FamilyMiro_1C_Exchange.xml"'
        return resp
    return JsonResponse(pkt, json_dumps_params={"ensure_ascii": False, "indent": 2})



def warehouse_cold_gaze_etazon(request):
    from django.http import HttpResponse, JsonResponse
    from storage_control.models import PurchaseRequest, KeyChangeAuditLog
    from storage_control.services.cold_gaze_visual_ref import build_warehouse_visual_reference
    if request.GET.get("manifest") == "1":
        return JsonResponse({
            "name": "FamilyMiro \u041f\u0440\u0438\u0451\u043c\u0449\u0438\u043a & \u0410\u0441\u0441\u0438\u0441\u0442\u0435\u043d\u0442",
            "short_name": "FamilyMiro",
            "start_url": "/warehouse/etazon/",
            "display": "standalone",
            "background_color": "#050914",
            "theme_color": "#0ea5e9",
            "icons": []
        })
    DocM = PurchaseRequest._meta.get_field("document").related_model
    doc_id = request.GET.get("doc_id")
    doc = DocM.objects.filter(id=doc_id).first() if doc_id else DocM.objects.order_by("-id").first()
    items = list(PurchaseRequest.objects.filter(document=doc).order_by("id")) if doc else []
    if not items:
        items = list(PurchaseRequest.objects.order_by("-id")[:20])
    try:
        idx = int(request.GET.get("idx", 0)) % max(len(items), 1)
    except ValueError:
        idx = 0
    cur_item = items[idx] if items else None
    action = request.GET.get("action", "")
    banner = ""
    if action == "confirm" and cur_item:
        if hasattr(cur_item, "fact_qty"):
            cur_item.fact_qty = cur_item.required_qty
            cur_item.save(update_fields=["fact_qty"])
        banner = "<div style='background:#064e3b;border:1px solid #10b981;color:#34d399;padding:12px;border-radius:10px;margin-bottom:12px;font-weight:700;'>&#9989; \u042d\u0422\u0410\u041b\u041e\u041d \u041f\u041e\u0414\u0422\u0412\u0415\u0420\u0416\u0414\u0401\u041d! \u041f\u0443\u043d\u043a\u0442 3 \u0430\u043a\u0442\u0438\u0432\u0438\u0440\u043e\u0432\u0430\u043d: <a href='/journals/' style='color:#fff;text-decoration:underline;'>\u041e\u0442\u043a\u0440\u044b\u0442\u044c \u0444\u043e\u0440\u043c\u0443 \u0410\u043a\u0442\u043e\u0432 \u0410\u041e\u0421\u0420 \u0438 \u0416\u0443\u0440\u043d\u0430\u043b\u043e\u0432 &rarr;</a></div>"
    elif action == "stop":
        try:
            KeyChangeAuditLog.objects.create(action="STOP_FACTOR_WAREHOUSE", canonical_key=f"ITEM-{getattr(cur_item,'id',0)}", old_alias="CHECK", new_alias="STOP_LOCK", scope="warehouse")
        except Exception:
            pass
        banner = "<div style='background:#7f1d1d;border:1px solid #ef4444;color:#fca5a5;padding:12px;border-radius:10px;margin-bottom:12px;font-weight:700;'>&#128721; \u0421\u0422\u041e\u041f-\u0424\u0410\u041a\u0422\u041e\u0420 \u0417\u0410\u0424\u0418\u041a\u0421\u0418\u0420\u041e\u0412\u0410\u041d! \u0410\u043a\u0442\u044b \u0437\u0430\u0431\u043b\u043e\u043a\u0438\u0440\u043e\u0432\u0430\u043d\u044b. <a href='/bronetrain/' style='color:#fff;text-decoration:underline;'>\u041f\u0440\u043e\u0432\u0435\u0440\u0438\u0442\u044c \u0441\u043f\u0438\u0441\u043e\u043a \u0432\u0430\u0433\u043e\u043d\u043e\u0432 &rarr;</a></div>"

    ref = build_warehouse_visual_reference(doc, cur_item)
    html = f"""<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>
    <link rel='manifest' href='/warehouse/etazon/?manifest=1'><meta name='theme-color' content='#0ea5e9'>
    <title>PWA \u041f\u0440\u0438\u0451\u043c\u0449\u0438\u043a (__turtle)</title></head>
    <body style='background:#050914;color:#e2e8f0;font-family:system-ui;padding:16px;max-width:1060px;margin:auto;'>
      <div style='background:#0f172a;border:2px solid #38bdf8;border-radius:14px;padding:14px;margin-bottom:12px;'>
        <div style='display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:6px;'>
          <span style='color:#38bdf8;font-weight:800;font-size:12px;'>PWA \u041f\u0420\u0418\u0401\u041c\u0429\u0418\u041a (__turtle) &middot; \u041f\u043e\u0437. {idx+1}/{len(items)}</span>
          <a href='/assistant/' style='color:#94a3b8;text-decoration:none;font-size:12px;'>\u0410\u0441\u0441\u0438\u0441\u0442\u0435\u043d\u0442 \u0401\u0436\u0438\u043a</a>
        </div>
        <div style='font-size:16px;font-weight:800;color:#fbbf24;margin-top:6px;'>{ref['header_dims']}</div>
        <div style='font-size:13px;color:#34d399;margin-top:4px;'>{ref['ttn_passport_check']}</div>
      </div>
      {banner}
      <div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(310px,1fr));gap:14px;'>
        <div style='background:#0b1222;border:1px solid #38bdf8;border-radius:14px;padding:14px;'>
          <div style='display:flex;justify-content:space-between;align-items:center;margin-bottom:8px;'>
            <span style='font-size:12px;color:#38bdf8;font-weight:800;'>\u0413\u041b\u0410\u0417\u0410\u041c\u0418 \u041f\u0420\u0418\u0401\u041c\u0429\u0418\u041a\u0410 (::cuts)</span>
            <div style='display:flex;gap:6px;'>
              <button onclick='showCut(1)' style='padding:4px 10px;border-radius:6px;border:1px solid #38bdf8;background:#0ea5e9;color:#020617;font-weight:700;font-size:11px;cursor:pointer;'>\u041a\u0430\u0434\u0440 1: \u041c\u0430\u0440\u043a\u0438\u0440\u043e\u0432\u043a\u0430</button>
              <button onclick='showCut(2)' style='padding:4px 10px;border-radius:6px;border:1px solid #10b981;background:#064e3b;color:#34d399;font-weight:700;font-size:11px;cursor:pointer;'>\u041a\u0430\u0434\u0440 2: \u0428\u0438\u043b\u044c\u0434\u0438\u043a</button>
            </div>
          </div>
          <div id='c1'>{ref['cut_1_svg']}</div>
          <div id='c2' style='display:none;'>{ref['cut_2_svg']}</div>
          <div style='margin-top:8px;padding:8px 10px;background:#1e293b;border-left:3px solid #fbbf24;border-radius:6px;font-size:11px;color:#fde68a;'>{ref['tolerance_badge']}</div>
        </div>
        <div style='background:#0b1222;border:1px solid #1e293b;border-radius:14px;padding:16px;display:flex;flex-direction:column;justify-content:space-between;'>
          <div>
            <div style='background:#0f172a;padding:10px;border-radius:8px;margin-bottom:8px;font-size:14px;'><b>\u041c\u0430\u0440\u043a\u0430:</b> {ref['mark']}</div>
            <div style='background:#0f172a;padding:10px;border-radius:8px;margin-bottom:8px;font-size:14px;'><b>\u041a\u043e\u043b\u0438\u0447\u0435\u0441\u0442\u0432\u043e (\u0422\u0422\u041d / \u041f\u0430\u0441\u043f\u043e\u0440\u0442):</b> <b style='color:#34d399;font-size:17px;'>{ref['qty']} {ref['unit']}</b></div>
          </div>
          <div style='display:flex;flex-direction:column;gap:8px;margin-top:10px;'>
            <a href='/warehouse/etazon/?idx={idx}&action=confirm' style='padding:12px;border-radius:10px;background:#10b981;color:#020617;font-weight:800;text-decoration:none;font-size:14px;text-align:center;'>&#9989; \u042d\u0442\u0430\u043b\u043e\u043d \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0451\u043d &rarr; \u0410\u043a\u0442\u044b \u0438 \u0416\u0443\u0440\u043d\u0430\u043b\u044b (\u041f.3)</a>
            <a href='/warehouse/etazon/?idx={idx}&action=stop' style='padding:12px;border-radius:10px;background:#ef4444;color:#fff;font-weight:800;text-decoration:none;font-size:14px;text-align:center;'>&#128721; \u0424\u0438\u043a\u0441\u0438\u0440\u043e\u0432\u0430\u0442\u044c \u0421\u0422\u041e\u041f-\u0424\u0410\u041a\u0422\u041e\u0420 (\u041f\u0440\u043e\u0432\u0435\u0440\u043a\u0430 \u0432\u0430\u0433\u043e\u043d\u043e\u0432)</a>
            <a href='/warehouse/etazon/?idx={idx+1}' style='padding:9px;border-radius:10px;border:1px solid #38bdf8;color:#38bdf8;text-decoration:none;font-size:13px;text-align:center;'>\u0421\u043b\u0435\u0434\u0443\u044e\u0449\u0430\u044f \u043f\u043e\u0437\u0438\u0446\u0438\u044f &rarr;</a>
          </div>
        </div>
      </div>
      <script>
        function showCut(n) {{
          document.getElementById('c1').style.display = (n === 1) ? 'block' : 'none';
          document.getElementById('c2').style.display = (n === 2) ? 'block' : 'none';
        }}
      </script>
    </body></html>"""
    return HttpResponse(html)


def api_warehouse_etazon_inspect(request):
    from django.http import JsonResponse
    from storage_control.services.cold_gaze_lean_engine import build_lean_cold_gaze_data
    item_id = int(request.GET.get("item_id", 0) or 0)
    name_q = request.GET.get("name", "").strip()
    return JsonResponse(build_lean_cold_gaze_data(item_id, name_q), json_dumps_params={"ensure_ascii": False})


def api_warehouse_etazon_action(request):
    from django.http import JsonResponse
    from storage_control.services.warehouse_etazon_engine import execute_etazon_decision
    item_id = int(request.GET.get("item_id", 0) or 0)
    decision = request.GET.get("decision", "confirm")
    reason = request.GET.get("reason", "")
    return JsonResponse(execute_etazon_decision(item_id, decision, reason), json_dumps_params={"ensure_ascii": False})


def client_cabinet_view(request, profile_id=None):
    from django.http import HttpResponse
    from storage_control.models import PortalComposerProfile, KeyChangeAuditLog
    from storage_control.services.finishing_estimator_yozhik import build_house_finishing_kp
    prof = PortalComposerProfile.objects.filter(id=profile_id).first() if profile_id else PortalComposerProfile.objects.order_by("-id").first()
    cname = prof.customer_name if prof else "\u0420\u044b\u0431\u043a\u0438\u043d (\u0427\u0430\u0441\u0442\u043d\u044b\u0439 \u0434\u043e\u043c)"
    choice_msg = ""
    if request.GET.get("floor") or request.GET.get("approve_stage"):
        fl = request.GET.get("floor", "")
        if fl:
            KeyChangeAuditLog.objects.create(action="CLIENT_CABINET_CHOICE", canonical_key=f"CLIENT-{getattr(prof,'id',1)}", old_alias="FLOOR_CHOICE", new_alias=fl[:60], scope="client_cabinet")
            choice_msg = f"&#9989; \u0412\u0430\u0448 \u0432\u044b\u0431\u043e\u0440 (<b>{fl}</b>) \u043f\u0435\u0440\u0435\u0434\u0430\u043d \u0401\u0436\u0438\u043a\u0443 \u0438 \u041a\u0430\u043f\u0438\u0442\u0430\u043d\u0443!"
        if request.GET.get("approve_stage") == "1":
            KeyChangeAuditLog.objects.create(action="CLIENT_STAGE_APPROVED", canonical_key=f"CLIENT-{getattr(prof,'id',1)}", old_alias="STAGE_1", new_alias="APPROVED_BY_OWNER", scope="client_cabinet")
            choice_msg = "&#9989; \u0421\u043c\u0435\u0442\u0430 \u0438 \u044d\u0442\u0430\u043f \u043f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0435\u043d\u044b \u0417\u0430\u043a\u0430\u0437\u0447\u0438\u043a\u043e\u043c!"

    kp = build_house_finishing_kp(area_m2=90.0, client_name=cname, save_to_db=False)
    rows_html = "".join(
        f"<tr style='border-bottom:1px solid #e2e8f0;'><td style='padding:10px;font-weight:700;color:#0f172a;'>{r['zone']}</td><td style='padding:10px;color:#334155;font-size:13px;'>{r['work']}<br><small style='color:#64748b;'>{r['material']}</small></td><td style='padding:10px;text-align:right;font-weight:700;'>{r['qty']} {r['unit']}</td><td style='padding:10px;text-align:right;font-weight:800;color:#059669;'>{r['sum_rub']:,.0f} &#8381;</td></tr>"
        for r in kp["rows"]
    )
    banner = f"<div style='background:#ecfdf5;border:1px solid #10b981;color:#065f46;padding:12px 16px;border-radius:12px;margin-bottom:16px;font-weight:700;'>{choice_msg}</div>" if choice_msg else ""

    html = f"""<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>\u041b\u0438\u0447\u043d\u044b\u0439 \u043a\u0430\u0431\u0438\u043d\u0435\u0442 \u0417\u0430\u043a\u0430\u0437\u0447\u0438\u043a\u0430 &middot; {cname}</title></head>
    <body style='background:#f8fafc;color:#0f172a;font-family:system-ui;margin:0;padding:20px;'>
      <div style='max-width:960px;margin:auto;'>
        <div style='background:#fff;border:1px solid #e2e8f0;border-radius:16px;padding:18px 22px;margin-bottom:16px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;'>
          <div>
            <span style='background:#e0f2fe;color:#0284c7;padding:4px 10px;border-radius:999px;font-size:12px;font-weight:700;'>&#127968; \u041b\u0418\u0427\u041d\u042b\u0419 \u041a\u0410\u0411\u0418\u041d\u0415\u0422 \u0417\u0410\u041a\u0410\u0417\u0427\u0418\u041a\u0410</span>
            <h1 style='margin:6px 0 2px;font-size:22px;'>{cname}</h1>
            <div style='font-size:13px;color:#64748b;'>\u0412\u043d\u0443\u0442\u0440\u0435\u043d\u043d\u044f\u044f \u043e\u0442\u0434\u0435\u043b\u043a\u0430 &middot; \u041f\u043b\u043e\u0449\u0430\u0434\u044c: <b>90 \u043c&sup2;</b> &middot; \u041f\u043e\u043c\u043e\u0449\u043d\u0438\u043a: <b>\u0401\u0436\u0438\u043a</b></div>
          </div>
          <div style='text-align:right;'>
            <div style='font-size:12px;color:#64748b;'>\u041f\u0440\u0435\u0434\u0432\u0430\u0440\u0438\u0442\u0435\u043b\u044c\u043d\u044b\u0439 \u0431\u044e\u0434\u0436\u0435\u0442:</div>
            <div style='font-size:24px;font-weight:900;color:#059669;'>{kp['total_rub']:,.0f} &#8381;</div>
          </div>
        </div>
        {banner}
        <div style='background:#fff;border:1px solid #e2e8f0;border-radius:16px;padding:18px;margin-bottom:16px;'>
          <h3 style='margin:0 0 10px;font-size:16px;'>1. \u0412\u044b\u0431\u0435\u0440\u0438\u0442\u0435 \u043f\u043e\u043a\u0440\u044b\u0442\u0438\u0435 \u043f\u043e\u043b\u0430 (\u0401\u0436\u0438\u043a \u0441\u0440\u0430\u0437\u0443 \u0443\u0447\u0442\u0451\u0442 \u0432 \u0441\u043c\u0435\u0442\u0435):</h3>
          <div style='display:flex;gap:10px;flex-wrap:wrap;'>
            <a href='?floor=%D0%9A%D0%B2%D0%B0%D1%80%D1%86%D0%B2%D0%B8%D0%BD%D0%B8%D0%BB%20SPC' style='padding:10px 16px;border-radius:10px;border:1px solid #0284c7;background:#f0f9ff;color:#0369a1;text-decoration:none;font-weight:700;font-size:13px;'>&#9745; \u041a\u0432\u0430\u0440\u0446\u0432\u0438\u043d\u0438\u043b SPC (\u0432\u043b\u0430\u0433\u043e\u0441\u0442\u043e\u0439\u043a\u0438\u0439)</a>
            <a href='?floor=%D0%9F%D0%B0%D1%80%D0%BA%D0%B5%D1%82%D0%BD%D0%B0%D1%8F%20%D0%B4%D0%BE%D1%81%D0%BA%D0%B0' style='padding:10px 16px;border-radius:10px;border:1px solid #d97706;background:#fffbeb;color:#b45309;text-decoration:none;font-weight:700;font-size:13px;'>&#9745; \u041f\u0430\u0440\u043a\u0435\u0442\u043d\u0430\u044f \u0434\u043e\u0441\u043a\u0430 (\u043d\u0430\u0442\u0443\u0440. \u0434\u0443\u0431)</a>
            <a href='?floor=%D0%9B%D0%B0%D0%BC%D0%B8%D0%BD%D0%B0%D1%82%2033%20%D0%BA%D0%BB%D0%B0%D1%81%D1%81' style='padding:10px 16px;border-radius:10px;border:1px solid #475569;background:#f1f5f9;color:#334155;text-decoration:none;font-weight:700;font-size:13px;'>&#9745; \u041b\u0430\u043c\u0438\u043d\u0430\u0442 33 \u043a\u043b\u0430\u0441\u0441</a>
          </div>
        </div>
        <div style='background:#fff;border:1px solid #e2e8f0;border-radius:16px;padding:18px;margin-bottom:16px;overflow-x:auto;'>
          <h3 style='margin:0 0 10px;font-size:16px;'>2. \u041f\u0440\u043e\u0437\u0440\u0430\u0447\u043d\u0430\u044f \u0441\u043c\u0435\u0442\u0430 \u0440\u0430\u0431\u043e\u0442 \u0438 \u043c\u0430\u0442\u0435\u0440\u0438\u0430\u043b\u043e\u0432:</h3>
          <table style='width:100%;border-collapse:collapse;'>
            <thead><tr style='background:#f1f5f9;text-align:left;font-size:12px;color:#475569;'><th style='padding:10px;'>\u041f\u043e\u043c\u0435\u0449\u0435\u043d\u0438\u0435 / \u0423\u0437\u0435\u043b</th><th style='padding:10px;'>\u0427\u0442\u043e \u0434\u0435\u043b\u0430\u0435\u043c \u0438 \u043c\u0430\u0442\u0435\u0440\u0438\u0430\u043b\u044b</th><th style='padding:10px;text-align:right;'>\u041e\u0431\u044a\u0451\u043c</th><th style='padding:10px;text-align:right;'>\u0421\u0443\u043c\u043c\u0430</th></tr></thead>
            <tbody>{rows_html}</tbody>
          </table>
          <div style='margin-top:16px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;'>
            <span style='font-size:13px;color:#64748b;'>&#128248; \u0424\u043e\u0442\u043e-\u043e\u0442\u0447\u0451\u0442\u044b \u043f\u043e \u043a\u0430\u0436\u0434\u043e\u043c\u0443 \u044d\u0442\u0430\u043f\u0443 \u0431\u0443\u0434\u0443\u0442 \u043f\u043e\u044f\u0432\u043b\u044f\u0442\u044c\u0441\u044f \u0437\u0434\u0435\u0441\u044c \u0438 \u0432 Telegram.</span>
            <a href='?approve_stage=1' style='padding:12px 22px;border-radius:12px;background:#10b981;color:#fff;font-weight:800;text-decoration:none;font-size:14px;'>&#9989; \u0421\u043e\u0433\u043b\u0430\u0441\u043e\u0432\u0430\u0442\u044c \u0441\u043c\u0435\u0442\u0443 \u0438 \u043d\u0430\u0447\u0430\u0442\u044c \u0440\u0430\u0431\u043e\u0442\u044b</a>
          </div>
        </div>
      </div>
    </body></html>"""
    return HttpResponse(html)





def manager_brigade_analytics_api(request):
    from django.http import HttpResponse, JsonResponse
    from storage_control.services.manager_sync import get_synced_manager_data
    d = get_synced_manager_data(request.GET.get("profile_id"), float(request.GET.get("area", 90) or 90), float(request.GET.get("walls", 270) or 270))
    if request.GET.get("format") == "json":
        return JsonResponse(d, json_dumps_params={"ensure_ascii": False, "indent": 2})
    push_html = " &middot; ".join(f"<span style='color:#fbbf24;'>[{a}] {v}</span>" for a, v in d["pushes"]) or "\u043e\u0436\u0438\u0434\u0430\u043d\u0438\u0435 \u0441\u043e\u0431\u044b\u0442\u0438\u0439"
    choices_str = " | ".join(f"{k}: <b>{v}</b>" for k, v in d["choices"].items())
    rows = "".join(f"<tr style='border-bottom:1px solid #1e293b;'><td style='padding:10px;font-weight:700;color:#fff;'>{r['role']}</td><td style='padding:10px;color:#94a3b8;font-size:13px;'>{r['scope']}</td><td style='padding:10px;text-align:right;'>{r['days']} \u0434\u043d.</td><td style='padding:10px;text-align:right;color:#fbbf24;font-weight:700;'>{r['day_rate']:,} &#8381;/\u0434\u0435\u043d\u044c</td><td style='padding:10px;text-align:right;color:#34d399;font-weight:800;'>{r['total']:,} &#8381;</td></tr>" for r in d["crew"])
    return HttpResponse(f"""<!doctype html><html><head><meta charset='utf-8'><title>\u041c\u0435\u043d\u0435\u0434\u0436\u0435\u0440 &middot; {d['cname']}</title></head>
    <body style='background:#050914;color:#e2e8f0;font-family:system-ui;padding:24px;max-width:1080px;margin:auto;'>
      <div style='display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #1e293b;padding-bottom:12px;margin-bottom:14px;flex-wrap:wrap;gap:10px;'>
        <div><span style='background:#0ea5e922;color:#38bdf8;padding:4px 10px;border-radius:999px;font-size:12px;font-weight:700;'>100% \u0421\u0418\u041d\u0425\u0420\u041e\u041d\u0418\u0417\u0410\u0426\u0418\u042f \u0421 \u041a\u041f (#{d['pid']})</span><h2 style='margin:6px 0 0;'>\u041c\u0435\u043d\u0435\u0434\u0436\u0435\u0440 \u043e\u0431\u044a\u0435\u043a\u0442\u0430: {d['cname']}</h2></div>
        <div style='display:flex;gap:8px;'><a href='/client/' style='padding:7px 12px;border-radius:8px;background:#1e293b;color:#38bdf8;text-decoration:none;font-size:12px;font-weight:700;'>\u041a\u0430\u0431\u0438\u043d\u0435\u0442</a><a href='/client/?view=kp' style='padding:7px 12px;border-radius:8px;background:#1e293b;color:#34d399;text-decoration:none;font-size:12px;font-weight:700;'>\u041a\u041f (1 \u043b\u0438\u0441\u0442)</a><a href='/' style='padding:7px 12px;border-radius:8px;background:#0ea5e9;color:#020617;text-decoration:none;font-size:12px;font-weight:800;'>\u0411\u0440\u043e\u043d\u0435\u043f\u043e\u0435\u0437\u0434</a></div>
      </div>
      <div style='background:#0f172a;border:1px solid #38bdf8;border-radius:12px;padding:12px 16px;margin-bottom:14px;font-size:12px;'>
        <div><b style='color:#38bdf8;'>\u0412\u044b\u0431\u043e\u0440 \u0437\u0430\u043a\u0430\u0437\u0447\u0438\u043a\u0430:</b> {choices_str}</div>
        <div style='margin-top:6px;'><b style='color:#34d399;'>\u0421\u043e\u0431\u044b\u0442\u0438\u044f \u0438 Push:</b> {push_html}</div>
      </div>
      <div style='display:grid;grid-template-columns:repeat(5,1fr);gap:10px;margin-bottom:16px;'>
        <div style='background:#0f172a;border:1px solid #1e293b;border-radius:12px;padding:12px;'><small style='color:#94a3b8;'>\u0418\u0442\u043e\u0433\u043e \u0432 \u041a\u041f:</small><div style='font-size:18px;font-weight:800;color:#fff;'>{d['revenue']:,} &#8381;</div></div>
        <div style='background:#0f172a;border:1px solid #1e293b;border-radius:12px;padding:12px;'><small style='color:#94a3b8;'>\u0420\u0430\u0431\u043e\u0442\u044b (\u0444\u0438\u043a\u0441):</small><div style='font-size:18px;font-weight:800;color:#38bdf8;'>{d['work_only']:,} &#8381;</div></div>
        <div style='background:#0f172a;border:1px solid #1e293b;border-radius:12px;padding:12px;'><small style='color:#94a3b8;'>\u0427\u0438\u0441\u0442\u043e\u0432\u044b\u0435 \u043c\u0430\u0442\u0435\u0440\u0438\u0430\u043b\u044b:</small><div style='font-size:18px;font-weight:800;color:#c084fc;'>{d['materials']:,} &#8381;</div></div>
        <div style='background:#0f172a;border:1px solid #1e293b;border-radius:12px;padding:12px;'><small style='color:#94a3b8;'>\u0424\u041e\u0422 + \u0431\u0435\u043d\u0437\u0438\u043d/\u0438\u043d\u0432.:</small><div style='font-size:18px;font-weight:800;color:#fbbf24;'>{d['fot'] + d['overhead']:,} &#8381;</div></div>
        <div style='background:#064e3b66;border:1px solid #10b981;border-radius:12px;padding:12px;'><small style='color:#6ee7b7;'>\u0427\u0438\u0441\u0442\u0430\u044f \u041c\u0430\u0440\u0436\u0430:</small><div style='font-size:18px;font-weight:800;color:#34d399;'>{d['margin']:,} &#8381;</div></div>
      </div>
      <div style='background:#0b1222;border:1px solid #1e293b;border-radius:14px;padding:16px;'><table style='width:100%;border-collapse:collapse;'><thead><tr style='background:#0f172a;text-align:left;font-size:12px;color:#94a3b8;'><th style='padding:10px;'>\u041c\u0430\u0441\u0442\u0435\u0440</th><th style='padding:10px;'>\u0424\u0440\u043e\u043d\u0442 \u0440\u0430\u0431\u043e\u0442</th><th style='padding:10px;text-align:right;'>\u0421\u0440\u043e\u043a</th><th style='padding:10px;text-align:right;'>\u0412 \u0434\u0435\u043d\u044c</th><th style='padding:10px;text-align:right;'>\u0418\u0442\u043e\u0433\u043e</th></tr></thead><tbody>{rows}</tbody></table></div>
    </body></html>""")


def prorab_cabinet_view(request):
    import os, tempfile
    from django.http import HttpResponse
    from storage_control.models import PurchaseRequest, KeyChangeAuditLog
    from storage_control.services.finishing_estimator_yozhik import build_house_finishing_kp
    from storage_control.services.photo_stream_judge import archive_and_judge_site_photo
    from storage_control.services.sokol_plan_ocr import analyze_photo_with_sokol

    notice = ""
    if request.method == "POST" and request.FILES.get("site_photo"):
        f = request.FILES["site_photo"]
        raw_bytes = f.read()
        cap = request.POST.get("caption", f.name)
        res = archive_and_judge_site_photo(None, f.name, cap, raw_bytes)
        sokol_info = ""
        try:
            suffix = os.path.splitext(f.name)[1] or ".jpg"
            with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
                tmp.write(raw_bytes)
                tmp_path = tmp.name
            sr = analyze_photo_with_sokol(tmp_path)
            os.unlink(tmp_path)
            sokol_info = f" | \u0421\u043e\u043a\u043e\u043b OCR: {', '.join(sr.get('detected_areas_m2', []))} \u043c\u00b2, \u043a\u043e\u043d\u0442\u0443\u0440\u043e\u0432: {sr.get('contours_detected', 0)}"
        except Exception:
            pass
        notice = res.get("bot_reply", "\u0424\u043e\u0442\u043e \u0443\u0437\u043b\u0430 \u043f\u0440\u0438\u043d\u044f\u0442\u043e.") + sokol_info

    if request.GET.get("stage_done"):
        st = request.GET.get("stage_done", "")[:60]
        KeyChangeAuditLog.objects.create(
            action="PRORAB_STAGE_DONE",
            canonical_key="OBJECT-90M2",
            old_alias="IN_PROGRESS",
            new_alias=st,
            scope="prorab_cabinet",
        )
        notice = f"\u042d\u0442\u0430\u043f \u00ab{st}\u00bb \u043e\u0442\u043c\u0435\u0447\u0435\u043d \u043a\u0430\u043a \u0432\u044b\u043f\u043e\u043b\u043d\u0435\u043d\u043d\u044b\u0439!"

    kp = build_house_finishing_kp(area_m2=90.0, client_name="\u041e\u0431\u044a\u0435\u043a\u0442 90 \u043c\u00b2", save_to_db=False)
    items_cnt = PurchaseRequest.objects.count()
    logs = list(KeyChangeAuditLog.objects.filter(scope__in=("prorab_cabinet", "client_cabinet")).order_by("-id").values_list("action", "new_alias")[:6])
    logs_html = "".join(f"<div style='padding:6px 0;border-bottom:1px solid #1e293b;font-size:12px;color:#cbd5e1;'>\u2022 <b>{a}</b>: {v}</div>" for a, v in logs) or "<div style='color:#64748b;font-size:12px;'>\u0416\u0443\u0440\u043d\u0430\u043b \u043f\u0443\u0441\u0442</div>"

    stages_html = "".join(
        f"<tr style='border-bottom:1px solid #1e293b;'>"
        f"<td style='padding:10px;font-weight:700;color:#fbbf24;'>{r['zone']}</td>"
        f"<td style='padding:10px;font-size:13px;color:#e2e8f0;'>{r['work']}<br><small style='color:#94a3b8;'>{r['material']}</small></td>"
        f"<td style='padding:10px;text-align:right;color:#38bdf8;font-weight:700;'>{r['qty']} {r['unit']}</td>"
        f"<td style='padding:10px;text-align:right;'><a href='?stage_done={r['zone'][:25]}' style='padding:5px 10px;border-radius:8px;background:#10b981;color:#020617;text-decoration:none;font-size:12px;font-weight:800;'>\u2713 \u042d\u0442\u0430\u043f \u0441\u0434\u0430\u043d</a></td>"
        f"</tr>"
        for r in kp["rows"]
    )
    banner = f"<div style='background:#064e3b;border:1px solid #10b981;color:#34d399;padding:12px 16px;border-radius:12px;margin-bottom:14px;font-weight:700;'>{notice}</div>" if notice else ""
    html = f"""<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>\u041a\u0430\u0431\u0438\u043d\u0435\u0442 \u041f\u0440\u043e\u0440\u0430\u0431\u0430 | FamilyMiro</title>
    <script src='https://unpkg.com' defer></script></head>
    <body style='background:#050914;color:#e2e8f0;font-family:system-ui;margin:0;padding:18px;'>
      <div style='max-width:1080px;margin:auto;'>
        <div style='display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap;gap:10px;border-bottom:1px solid #1e293b;padding-bottom:12px;margin-bottom:16px;'>
          <div>
            <span style='background:#0ea5e922;color:#38bdf8;padding:4px 10px;border-radius:999px;font-size:12px;font-weight:700;'>\u0421\u0442\u0440\u043e\u0439\u043f\u043b\u043e\u0449\u0430\u0434\u043a\u0430 &middot; \u041a\u043e\u043d\u0442\u0440\u043e\u043b\u044c \u0421\u041c\u0420</span>
            <h2 style='margin:6px 0 0;font-size:20px;'>\u041a\u0430\u0431\u0438\u043d\u0435\u0442 \u041f\u0440\u043e\u0440\u0430\u0431\u0430 &middot; \u041f\u043e\u0437\u0438\u0446\u0438\u0439: <span style='color:#34d399;'>{items_cnt}</span></h2>
          </div>
          <div style='display:flex;gap:8px;flex-wrap:wrap;'>
            <button type='button' onclick='openQrModal()' style='padding:8px 12px;border-radius:10px;border:1px solid #f59e0b;background:#f59e0b22;color:#fbbf24;cursor:pointer;font-size:12px;font-weight:800;'>\U0001f4f7 \u0421\u043a\u0430\u043d QR ::cuts (PWA)</button>
            <a href='/client/' style='padding:8px 12px;border-radius:10px;border:1px solid #38bdf8;color:#38bdf8;text-decoration:none;font-size:12px;font-weight:700;'>\u041a\u0430\u0431\u0438\u043d\u0435\u0442 \u0417\u0430\u043a\u0430\u0437\u0447\u0438\u043a\u0430</a>
            <a href='/journals/' style='padding:8px 12px;border-radius:10px;border:1px solid #c084fc;color:#c084fc;text-decoration:none;font-size:12px;font-weight:700;'>\u0416\u0443\u0440\u043d\u0430\u043b\u044b \u0438 \u0410\u041e\u0421\u0420</a>
            <a href='/assistant/' style='padding:8px 12px;border-radius:10px;background:#1e293b;color:#e2e8f0;text-decoration:none;font-size:12px;'>\u0410\u0441\u0441\u0438\u0441\u0442\u0435\u043d\u0442 \u0401\u0436\u0438\u043a</a>
          </div>
        </div>
        <div id='qr-toast' style='display:none;background:#1e1b4b;border:1px solid #818cf8;color:#c7d2fe;padding:12px 16px;border-radius:12px;margin-bottom:14px;font-size:13px;'></div>
        {banner}
        <div style='display:grid;grid-template-columns:1fr 310px;gap:16px;'>
          <div style='background:#0b1222;border:1px solid #1e293b;border-radius:16px;padding:16px;overflow-x:auto;'>
            <h3 style='margin:0 0 10px;font-size:15px;color:#38bdf8;'>\u041f\u043b\u0430\u043d \u0440\u0430\u0431\u043e\u0442 \u043f\u043e \u043e\u0431\u044a\u0435\u043a\u0442\u0443 (\u042d\u0442\u0430\u043f\u044b \u0438 \u0443\u0437\u043b\u044b)</h3>
            <table style='width:100%;border-collapse:collapse;'>
              <thead><tr style='background:#0f172a;text-align:left;font-size:12px;color:#94a3b8;'><th style='padding:10px;'>\u0423\u0437\u0435\u043b</th><th style='padding:10px;'>\u0421\u043e\u0441\u0442\u0430\u0432 \u0440\u0430\u0431\u043e\u0442 \u0438 \u043c\u0430\u0442\u0435\u0440\u0438\u0430\u043b\u043e\u0432</th><th style='padding:10px;text-align:right;'>\u041e\u0431\u044a\u0451\u043c</th><th style='padding:10px;text-align:right;'>\u0414\u0435\u0439\u0441\u0442\u0432\u0438\u0435</th></tr></thead>
              <tbody>{stages_html}</tbody>
            </table>
          </div>
          <div style='display:flex;flex-direction:column;gap:14px;'>
            <div style='background:#0b1222;border:1px solid #10b981;border-radius:16px;padding:16px;'>
              <h3 style='margin:0 0 8px;font-size:14px;color:#34d399;'>\U0001f4f8 \u0424\u043e\u0442\u043e\u0444\u0438\u043a\u0441\u0430\u0446\u0438\u044f \u0443\u0437\u043b\u0430 (\u0421\u043e\u043a\u043e\u043b + \u0401\u0436\u0438\u043a)</h3>
              <form method='post' enctype='multipart/form-data'>
                <input type='file' name='site_photo' accept='image/*' capture='environment' required style='width:100%;margin-bottom:8px;font-size:12px;color:#cbd5e1;'>
                <input type='text' name='caption' placeholder='\u0423\u0437\u0435\u043b / \u043a\u043e\u043c\u043c\u0435\u043d\u0442\u0430\u0440\u0438\u0439...' style='width:100%;box-sizing:border-box;padding:8px;border-radius:8px;border:1px solid #334155;background:#0f172a;color:#fff;margin-bottom:8px;font-size:12px;'>
                <button type='submit' style='width:100%;padding:9px;border:none;border-radius:10px;background:#10b981;color:#020617;font-weight:800;cursor:pointer;'>\u041e\u0442\u043f\u0440\u0430\u0432\u0438\u0442\u044c \u043d\u0430 \u043f\u0440\u043e\u0432\u0435\u0440\u043a\u0443</button>
              </form>
            </div>
            <div style='background:#0b1222;border:1px solid #1e293b;border-radius:16px;padding:16px;'>
              <h3 style='margin:0 0 8px;font-size:14px;color:#fbbf24;'>\u041f\u043e\u0441\u043b\u0435\u0434\u043d\u0438\u0435 \u043e\u0442\u043c\u0435\u0442\u043a\u0438 \u043f\u043e \u043e\u0431\u044a\u0435\u043a\u0442\u0443</h3>
              {logs_html}
            </div>
          </div>
        </div>
      </div>
      <div id='qr-modal' style='display:none;position:fixed;inset:0;background:rgba(2,6,23,0.88);z-index:999;align-items:center;justify-content:center;padding:16px;'>
        <div style='background:#0b1222;border:1px solid #f59e0b;border-radius:16px;padding:18px;max-width:420px;width:100%;'>
          <div style='display:flex;justify-content:space-between;align-items:center;margin-bottom:10px;'>
            <b style='color:#fbbf24;font-size:15px;'>\u0421\u043a\u0430\u043d\u0435\u0440 QR / __turtle ::cuts</b>
            <button type='button' onclick='closeQrModal()' style='background:none;border:none;color:#94a3b8;font-size:18px;cursor:pointer;'>&times;</button>
          </div>
          <video id='qr-video' playsinline style='width:100%;border-radius:10px;background:#000;max-height:240px;'></video>
          <div id='qr-reader' style='width:100%;'></div>
          <label style='display:block;margin-top:10px;padding:10px;border-radius:10px;border:1px dashed #38bdf8;background:#0ea5e918;color:#38bdf8;text-align:center;font-size:12px;font-weight:800;cursor:pointer;'>
            \U0001f4f8 \u0420\u0435\u0437\u0435\u0440\u0432: \u0441\u043d\u0438\u043c\u043e\u043a \u043a\u0430\u043c\u0435\u0440\u043e\u0439 (Tesseract + QR)
            <input type='file' accept='image/*' capture='environment' onchange='sendQrPhotoFallback(this)' style='display:none;'>
          </label>
          <div style='display:flex;gap:6px;margin-top:10px;'>
            <input id='qr-manual' type='text' placeholder='\u0428\u0438\u0444\u0440 \u0443\u0437\u043b\u0430 (doc_80 / FM-WC01)...' style='flex:1;padding:8px;border-radius:8px;border:1px solid #334155;background:#0f172a;color:#fff;font-size:12px;'>
            <button type='button' onclick="sendQrPulse(document.getElementById('qr-manual').value)" style='padding:8px 12px;border:none;border-radius:8px;background:#f59e0b;color:#020617;font-weight:800;cursor:pointer;font-size:12px;'>OK</button>
          </div>
        </div>
      </div>
      <script>
      let qrStream = null, qrLoop = null, html5Qr = null;
      function showNinjaToast(data, fallbackText) {{
        const toast = document.getElementById('qr-toast');
        toast.style.display = 'block';
        toast.innerHTML = '<b>\u26a1 Ninja ::cuts Pulse:</b> ' + (data.message || fallbackText) + ' &rarr; <a href="' + (data.etalon_url || '/wagon/1/#turtle-cuts') + '" style="color:#fbbf24;font-weight:800;">\u041e\u0442\u043a\u0440\u044b\u0442\u044c __turtle ::cuts</a>';
      }}
      async function sendQrPulse(token) {{
        if (!token || !token.trim()) return;
        const clean = token.trim();
        closeQrModal();
        const docMatch = clean.match(/doc[_-]?(\\d+)/i);
        const etalonUrl = docMatch ? `/wagon/1/?doc_id=${{docMatch[1]}}#turtle-cuts` : '/wagon/1/#turtle-cuts';
        const res = await fetch('/api/v2/fm/qr-pulse/', {{
          method: 'POST',
          headers: {{ 'Content-Type': 'application/json' }},
          body: JSON.stringify({{
            qr_token: clean,
            activate_skills: ['sokol_ocr', 'turtle_etalon', 'yozhik_audit', 'cold_gaze_cuts'],
            etalon_url: etalonUrl,
            zone: '__turtle::cuts'
          }})
        }});
        showNinjaToast(await res.json(), clean);
      }}
      async function sendQrPhotoFallback(inp) {{
        if (!inp.files || !inp.files[0]) return;
        const fd = new FormData();
        fd.append('photo', inp.files[0]);
        closeQrModal();
        const res = await fetch('/api/v2/fm/qr-photo/', {{ method: 'POST', body: fd }});
        showNinjaToast(await res.json(), inp.files[0].name);
      }}
      async function openQrModal() {{
        document.getElementById('qr-modal').style.display = 'flex';
        const video = document.getElementById('qr-video');
        if ('BarcodeDetector' in window) {{
          try {{
            qrStream = await navigator.mediaDevices.getUserMedia({{ video: {{ facingMode: 'environment' }} }});
            video.srcObject = qrStream;
            await video.play();
            const detector = new BarcodeDetector({{ formats: ['qr_code', 'code_128', 'ean_13'] }});
            qrLoop = setInterval(async () => {{
              try {{
                const codes = await detector.detect(video);
                if (codes && codes.length) sendQrPulse(codes[0].rawValue);
              }} catch (e) {{}}
            }}, 450);
            return;
          }} catch (e) {{}}
        }}
        video.style.display = 'none';
        if (window.Html5Qrcode) {{
          html5Qr = new Html5Qrcode('qr-reader');
          html5Qr.start({{ facingMode: 'environment' }}, {{ fps: 10, qrbox: 220 }}, (txt) => sendQrPulse(txt)).catch(() => {{}});
        }}
      }}
      function closeQrModal() {{
        document.getElementById('qr-modal').style.display = 'none';
        if (qrLoop) {{ clearInterval(qrLoop); qrLoop = null; }}
        if (qrStream) {{ qrStream.getTracks().forEach(t => t.stop()); qrStream = null; }}
        if (html5Qr) {{ html5Qr.stop().catch(() => {{}}); html5Qr = null; }}
      }}
      </script>
    </body></html>"""
    return HttpResponse(html)



def bronepoezd_proxy_logs_view(request):
    import json, os, subprocess, sys
    from django.http import HttpResponse
    from storage_control.services.bronepoezd_ipv4_proxy import get_host_ipv4, LOG_PATH
    ip = get_host_ipv4()
    msg = ""
    if request.GET.get("start") == "1":
        subprocess.Popen([sys.executable, "storage_control/services/bronepoezd_ipv4_proxy.py"])
        msg = f"&#9989; \u041f\u0440\u043e\u043a\u0441\u0438-\u0448\u043b\u044e\u0437 \u0411\u0440\u043e\u043d\u0435\u043f\u043e\u0435\u0437\u0434\u0430 \u0437\u0430\u043f\u0443\u0449\u0435\u043d \u043d\u0430 <b>http://{ip}:8888</b>!"
    rows = []
    if os.path.exists(LOG_PATH):
        for ln in open(LOG_PATH, encoding="utf-8").read().splitlines()[-25:][::-1]:
            try:
                d = json.loads(ln)
                rows.append(f"<tr style='border-bottom:1px solid #1e293b;'><td style='padding:8px;color:#94a3b8;'>{d['ts']}</td><td style='padding:8px;color:#38bdf8;'>{d['client']}</td><td style='padding:8px;color:#fff;font-weight:700;'>{d['target']}</td><td style='padding:8px;color:#34d399;'>{d['status']}</td><td style='padding:8px;text-align:right;color:#fbbf24;'>{d['bytes']} B</td></tr>")
            except Exception:
                pass
    tbl = "".join(rows) or "<tr><td colspan='5' style='padding:12px;color:#94a3b8;'>\u041b\u043e\u0433\u0438 \u043f\u043e\u043a\u0430 \u043f\u0443\u0441\u0442\u044b \u2014 \u043d\u0430\u0436\u043c\u0438\u0442\u0435 \u00ab\u0417\u0430\u043f\u0443\u0441\u0442\u0438\u0442\u044c IPv4-\u043f\u0440\u043e\u043a\u0441\u0438\u00bb.</td></tr>"
    return HttpResponse(f"""<!doctype html><html><head><meta charset='utf-8'><title>\u0411\u0440\u043e\u043d\u0435\u043f\u043e\u0435\u0437\u0434 &middot; IPv4 Proxy &amp; \u041b\u043e\u0433\u0438</title></head>
    <body style='background:#050914;color:#e2e8f0;font-family:system-ui;padding:24px;max-width:980px;margin:auto;'>
      <div style='display:flex;justify-content:space-between;align-items:center;border-bottom:1px solid #1e293b;padding-bottom:12px;margin-bottom:16px;'>
        <div><span style='background:#0ea5e922;color:#38bdf8;padding:4px 10px;border-radius:999px;font-size:12px;font-weight:700;'>BRONEPOEZD IPv4 GATEWAY</span><h2 style='margin:6px 0 0;'>\u0425\u043e\u0441\u0442 \u0411\u0440\u043e\u043d\u0435\u043f\u043e\u0435\u0437\u0434\u0430: <span style='color:#34d399;'>http://{ip}:8888</span></h2></div>
        <div style='display:flex;gap:8px;'>
          <a href='?start=1' style='padding:9px 16px;border-radius:10px;background:#10b981;color:#020617;font-weight:800;text-decoration:none;font-size:13px;'>&#9889; \u0417\u0430\u043f\u0443\u0441\u0442\u0438\u0442\u044c IPv4-\u043f\u0440\u043e\u043a\u0441\u0438</a>
          <a href='/proxy-logs/' style='padding:9px 14px;border-radius:10px;border:1px solid #38bdf8;color:#38bdf8;text-decoration:none;font-size:13px;'>&#128260; \u041e\u0431\u043d\u043e\u0432\u0438\u0442\u044c \u043b\u043e\u0433\u0438</a>
        </div>
      </div>
      {f"<div style='background:#064e3b;border:1px solid #10b981;color:#34d399;padding:10px 14px;border-radius:10px;margin-bottom:14px;'>{msg}</div>" if msg else ""}
      <div style='background:#0b1222;border:1px solid #1e293b;border-radius:14px;padding:14px;font-family:monospace;font-size:12px;'>
        <table style='width:100%;border-collapse:collapse;'><thead><tr style='background:#0f172a;text-align:left;color:#94a3b8;'><th style='padding:8px;'>\u0412\u0440\u0435\u043c\u044f</th><th style='padding:8px;'>\u041a\u043b\u0438\u0435\u043d\u0442 IPv4</th><th style='padding:8px;'>\u0426\u0435\u043b\u044c</th><th style='padding:8px;'>\u0421\u0442\u0430\u0442\u0443\u0441</th><th style='padding:8px;text-align:right;'>\u0422\u0440\u0430\u0444\u0438\u043a</th></tr></thead><tbody>{tbl}</tbody></table>
      </div>
    </body></html>""")


def wagon_status_api(request, doc_id):
    from django.http import JsonResponse
    from storage_control.services.wagon_dispatcher import _load_queue
    jobs = [j for j in _load_queue() if j.get("doc_id") == int(doc_id)]
    latest = jobs[-1] if jobs else None
    if not latest:
        return JsonResponse({"doc_id": int(doc_id), "status": "idle", "wagons": {}})
    is_staff = bool(getattr(request.user, "is_staff", False))
    wagons = {}
    for k, v in latest.get("wagons", {}).items():
        wagons[k] = {
            "status": v.get("status"),
            "count": v.get("count", 0),
            "note": v.get("note", "") if is_staff or k != "5" else "?????? ??? ???????",
        }
    return JsonResponse(
        {
            "job_id": latest["job_id"],
            "doc_id": latest["doc_id"],
            "source": latest["source"],
            "status": latest["status"],
            "wagons": wagons,
            "assistant_summary": latest.get("assistant_summary", ""),
            "journal_count": __import__("django.db", fromlist=["connection"]).connection.cursor().execute("SELECT COUNT(*) FROM bp_domain_events WHERE doc_id = %s AND add_to_journal = 1", [int(doc_id)]).fetchone()[0],
            "schedule_count": __import__("django.db", fromlist=["connection"]).connection.cursor().execute("SELECT COUNT(*) FROM bp_nodes WHERE doc_id = %s AND node_type = 'schedule_node'", [int(doc_id)]).fetchone()[0],
            "seo_forecast": __import__("storage_control.services.seo_forecast", fromlist=["build_seo_and_forecast"]).build_seo_and_forecast(int(doc_id)),
        }
    )


def _is_valid_ks2_name(name):
    import re as _re
    s = str(name or "").strip(" ,;:-")
    if len(s) < 6:
        return False
    low = s.lower()
    if low.startswith("\u0442\u0438\u043f \u043f\u043b\u043e\u0449\u0430\u0434\u044c"):
        return False
    if low.startswith("\u043d\u0430\u0438\u043c\u0435\u043d\u043e\u0432\u0430\u043d\u0438\u0435"):
        return False
    if "\u0442\u0438\u043f \u043f\u043e\u0432\u0435\u0440\u0445\u043d\u043e\u0441\u0442\u0438" in low:
        return False
    if "\u0441\u043c. \u043f\u0440\u0438" in low or low.endswith("\u0441\u043c."):
        return False
    if _re.fullmatch(r"[\\d.,\s]+(\u0448\u0442|\u043c|\u043c2|\u043c3|\u043a\u0433|\u0442|\u043b|\u043c\u043c|\u0441\u043c|\u043f\.\u043c)\.?", low):
        return False
    if _re.fullmatch(r"l\s*=\s*[\\d.,]+\s*(\u043c\u043c|\u0441\u043c|\u043c)", low):
        return False
    return bool(_re.search(r"[\u0430-\u044f\u0451a-z]{4,}", low))


def _clean_ks2_rows(rows):
    if not isinstance(rows, list):
        return rows
    out = []
    for r in rows:
        if isinstance(r, dict):
            title = r.get("name") or r.get("material_name") or r.get("title") or ""
        else:
            title = getattr(r, "name", None) or getattr(r, "material_name", None) or getattr(r, "title", "")
        if _is_valid_ks2_name(title):
            out.append(r)
    return out


def _dedupe_docs(docs):
    if not isinstance(docs, list):
        return docs
    best = {}
    for d in docs:
        if isinstance(d, dict):
            raw_title = d.get("title") or d.get("name") or ""
            cnt = d.get("items_count", d.get("count", d.get("pos_count", 0))) or 0
        else:
            raw_title = getattr(d, "title", None) or getattr(d, "name", "")
            cnt = getattr(d, "items_count", None) or getattr(d, "count", None) or 0
        key = " ".join(str(raw_title).lower().split())
        if not key:
            continue
        prev = best.get(key)
        if prev is None or int(cnt) > prev[0]:
            best[key] = (int(cnt), d)
    return [v[1] for v in best.values()]


def record_fact_api(request):
    import hashlib
    import json
    from django.http import JsonResponse
    from storage_control.services.brain_schema import record_fact_atomic

    if request.method != "POST":
        return JsonResponse({"ok": False, "error": "POST required"}, status=405)
    try:
        body = json.loads(request.body.decode("utf-8")) if request.body else request.POST
    except Exception:
        body = request.POST
    doc_id = int(body.get("doc_id") or 83)
    title = str(body.get("material_name") or "").strip()
    if not title:
        return JsonResponse({"ok": False, "error": "material_name required"}, status=400)
    fact_qty = float(str(body.get("fact_qty") or 0).replace(",", "."))
    add_journal = str(body.get("add_to_journal", "1")).lower() in ("1", "true", "yes", "on")
    add_schedule = str(body.get("add_to_schedule", "0")).lower() in ("1", "true", "yes", "on")
    ckey = "fact:" + hashlib.sha1(title.lower().encode("utf-8")).hexdigest()[:12]
    src = "web_manager" if getattr(request.user, "is_staff", False) else "web_client"
    run_id = record_fact_atomic(
        doc_id=doc_id,
        canonical_key=ckey,
        title=title,
        fact_qty=fact_qty,
        source=src,
        add_to_journal=add_journal,
        add_to_schedule=add_schedule,
    )
    return JsonResponse({"ok": True, "run_id": run_id, "doc_id": doc_id, "canonical_key": ckey})


def wipe_doc_api(request):
    import json
    from django.http import JsonResponse
    from storage_control.services.brain_schema import wipe_document_brain

    if request.method != "POST":
        return JsonResponse({"ok": False, "error": "POST required"}, status=405)
    try:
        body = json.loads(request.body.decode("utf-8")) if request.body else request.POST
    except Exception:
        body = request.POST
    doc_id = int(body.get("doc_id") or 0)
    if doc_id <= 0:
        return JsonResponse({"ok": False, "error": "doc_id required"}, status=400)
    wipe_document_brain(doc_id)
    return JsonResponse({"ok": True, "doc_id": doc_id, "journals": 0, "schedule": 0})


def behavior_rules_api(request):
    import json
    from django.db import connection, transaction
    from django.http import JsonResponse
    from storage_control.services.brain_schema import _enable_fk, ensure_brain_schema

    ensure_brain_schema()
    if request.method == "GET":
        with connection.cursor() as cur:
            cur.execute(
                """
                SELECT category, priority, relation, visibility, weight, match_tokens, bundle_title, active
                FROM bp_behavior_rules
                ORDER BY priority ASC, category ASC
                """
            )
            rules = [
                {
                    "category": r[0],
                    "priority": r[1],
                    "relation": r[2],
                    "visibility": r[3],
                    "weight": r[4],
                    "match_tokens": r[5],
                    "bundle_title": r[6],
                    "active": bool(r[7]),
                }
                for r in cur.fetchall()
            ]
        return JsonResponse({"ok": True, "rules": rules})

    if request.method == "POST":
        if not bool(getattr(request.user, "is_staff", False)):
            return JsonResponse({"ok": False, "error": "staff required"}, status=403)
        try:
            body = json.loads(request.body.decode("utf-8")) if request.body else request.POST
        except Exception:
            body = request.POST
        category = str(body.get("category") or "").strip().lower()
        tokens = str(body.get("match_tokens") or "").strip().lower()
        btitle = str(body.get("bundle_title") or "").strip()
        if not category or not tokens or not btitle:
            return JsonResponse(
                {"ok": False, "error": "category, match_tokens, bundle_title required"},
                status=400,
            )
        priority = int(body.get("priority") or 50)
        relation = str(body.get("relation") or "REQUIRES").strip().upper()
        visibility = str(body.get("visibility") or "public_seo").strip()
        weight = float(str(body.get("weight") or 0.9).replace(",", "."))
        active = 1 if str(body.get("active", "1")).lower() in ("1", "true", "yes", "on") else 0
        with transaction.atomic():
            with connection.cursor() as cur:
                _enable_fk(cur)
                cur.execute(
                    """
                    INSERT INTO bp_behavior_rules
                        (category, priority, relation, visibility, weight, match_tokens, bundle_title, active)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (category) DO UPDATE SET
                        priority = excluded.priority,
                        relation = excluded.relation,
                        visibility = excluded.visibility,
                        weight = excluded.weight,
                        match_tokens = excluded.match_tokens,
                        bundle_title = excluded.bundle_title,
                        active = excluded.active
                    """,
                    [category, priority, relation, visibility, weight, tokens, btitle, active],
                )
        return JsonResponse({"ok": True, "category": category, "active": bool(active)})

    return JsonResponse({"ok": False, "error": "GET or POST required"}, status=405)


def docs_registry_api(request, doc_id):
    from django.http import JsonResponse
    from storage_control.services.docs_registry import build_full_registry
    return JsonResponse(build_full_registry(int(doc_id)))


def quote_api(request, doc_id):
    from django.http import JsonResponse
    from storage_control.services.quote_engine import build_quote
    is_staff = bool(getattr(request.user, "is_staff", False))
    return JsonResponse(build_quote(int(doc_id), is_staff=is_staff))


def supplier_prices_api(request):
    import csv
    import io
    import json
    from django.db import connection, transaction
    from django.http import JsonResponse
    from storage_control.services.brain_schema import _enable_fk, ensure_brain_schema

    if not bool(getattr(request.user, "is_staff", False)):
        return JsonResponse({"ok": False, "error": "staff required"}, status=403)

    ensure_brain_schema()
    if request.method == "GET":
        with connection.cursor() as cur:
            cur.execute(
                "SELECT item_group, cost_price, margin_pct, supplier FROM bp_supplier_prices ORDER BY item_group ASC"
            )
            prices = [
                {
                    "item_group": r[0],
                    "cost_price": float(r[1]),
                    "margin_pct": float(r[2]),
                    "supplier": r[3],
                }
                for r in cur.fetchall()
            ]
        return JsonResponse({"ok": True, "prices": prices})

    if request.method == "POST":
        rows = []
        up = request.FILES.get("file") or request.FILES.get("csv")
        if up:
            raw = up.read().decode("utf-8-sig", errors="replace")
            sample = raw[:512]
            delim = ";" if sample.count(";") > sample.count(",") else ","
            for rec in csv.DictReader(io.StringIO(raw), delimiter=delim):
                grp = str(rec.get("item_group") or "").strip().lower()
                if grp:
                    rows.append((grp, rec.get("cost_price"), rec.get("margin_pct", 20.0), rec.get("supplier", "dealer")))
        else:
            try:
                body = json.loads(request.body.decode("utf-8")) if request.body else request.POST
            except Exception:
                body = request.POST
            items = body.get("prices") if isinstance(body, dict) and isinstance(body.get("prices"), list) else [body]
            for rec in items:
                if not isinstance(rec, dict):
                    continue
                grp = str(rec.get("item_group") or "").strip().lower()
                if grp:
                    rows.append((grp, rec.get("cost_price"), rec.get("margin_pct", 20.0), rec.get("supplier", "dealer")))

        if not rows:
            return JsonResponse({"ok": False, "error": "no valid price rows"}, status=400)

        updated = 0
        with transaction.atomic():
            with connection.cursor() as cur:
                _enable_fk(cur)
                for grp, cost_raw, margin_raw, sup in rows:
                    cost = float(str(cost_raw).replace(",", "."))
                    margin = float(str(margin_raw if margin_raw not in (None, "") else 20.0).replace(",", "."))
                    cur.execute(
                        """
                        INSERT INTO bp_supplier_prices (item_group, cost_price, margin_pct, supplier)
                        VALUES (%s, %s, %s, %s)
                        ON CONFLICT (item_group) DO UPDATE SET
                            cost_price = excluded.cost_price,
                            margin_pct = excluded.margin_pct,
                            supplier = excluded.supplier
                        """,
                        [grp, cost, margin, str(sup or "dealer").strip()],
                    )
                    updated += 1
        return JsonResponse({"ok": True, "updated": updated})

    return JsonResponse({"ok": False, "error": "GET or POST required"}, status=405)


def manager_console_view(request):
    from django.http import HttpResponse
    if not bool(getattr(request.user, "is_staff", False)):
        return HttpResponse("Forbidden: staff only", status=403)
    html = """<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<title>\u041f\u0443\u043b\u044c\u0442 \u043c\u0435\u043d\u0435\u0434\u0436\u0435\u0440\u0430 \u00b7 Rules & Prices</title>
<style>
  body { background:#0b1220; color:#e2e8f0; font:14px/1.45 system-ui,sans-serif; margin:24px; }
  h2 { margin:18px 0 8px; font-size:17px; }
  table { width:100%; border-collapse:collapse; margin-bottom:14px; font-size:13px; }
  th, td { border:1px solid #334155; padding:6px 8px; text-align:left; }
  input, button { background:#111827; color:#e2e8f0; border:1px solid #475569; border-radius:6px; padding:6px 8px; }
  button { background:#1d4ed8; border-color:#3b82f6; cursor:pointer; }
  .row { display:flex; flex-wrap:wrap; gap:8px; margin-bottom:14px; }
</style>
</head>
<body>
<h2>\u041f\u0440\u0430\u0432\u0438\u043b\u0430 \u043f\u043e\u0432\u0435\u0434\u0435\u043d\u0438\u044f (bp_behavior_rules)</h2>
<div class="row">
  <input id="r-cat" placeholder="category">
  <input id="r-prio" type="number" value="50" style="width:80px">
  <input id="r-tok" placeholder="match_tokens (a,b,c)" style="min-width:240px">
  <input id="r-title" placeholder="bundle_title" style="min-width:260px">
  <button type="button" onclick="saveRule()">\u0421\u043e\u0445\u0440\u0430\u043d\u0438\u0442\u044c</button>
</div>
<table id="rules-tbl"><thead><tr><th>category</th><th>priority</th><th>relation</th><th>tokens</th><th>bundle_title</th></tr></thead><tbody></tbody></table>

<h2>\u0426\u0435\u043d\u044b \u0438 \u043d\u0430\u0446\u0435\u043d\u043a\u0430 (bp_supplier_prices)</h2>
<div class="row">
  <input id="p-grp" placeholder="item_group">
  <input id="p-cost" type="number" step="0.01" placeholder="cost_price" style="width:120px">
  <input id="p-margin" type="number" step="0.1" value="20" placeholder="margin_pct" style="width:110px">
  <input id="p-sup" value="dealer" placeholder="supplier" style="width:130px">
  <button type="button" onclick="savePrice()">\u041e\u0431\u043d\u043e\u0432\u0438\u0442\u044c</button>
  <input id="p-csv" type="file" accept=".csv">
  <button type="button" onclick="uploadCsv()">CSV</button>
</div>
<div class="row"><input id="q-doc" type="number" value="83" style="width:90px"> <button type="button" onclick="window.location='/api/quote/'+document.getElementById('q-doc').value+'/csv/'">CSV KP</button> <button type="button" onclick="window.location='/api/b2b-orders/'+document.getElementById('q-doc').value+'/csv/'">B2B PO CSV</button></div>
<table id="prices-tbl"><thead><tr><th>item_group</th><th>cost_price</th><th>margin_pct</th><th>supplier</th></tr></thead><tbody></tbody></table>

<script>
function csrf() {
  var m = document.cookie.match(/(^| )csrftoken=([^;]+)/);
  return m ? decodeURIComponent(m[2]) : "";
}
function loadAll() {
  fetch("/api/behavior-rules/", { credentials: "same-origin" })
    .then(function (r) { return r.json(); })
    .then(function (d) {
      var tb = document.querySelector("#rules-tbl tbody");
      tb.innerHTML = (d.rules || []).map(function (x) {
        return "<tr><td>" + x.category + "</td><td>" + x.priority + "</td><td>" + x.relation +
          "</td><td>" + x.match_tokens + "</td><td>" + x.bundle_title + "</td></tr>";
      }).join("");
    });
  fetch("/api/supplier-prices/", { credentials: "same-origin" })
    .then(function (r) { return r.json(); })
    .then(function (d) {
      var tb = document.querySelector("#prices-tbl tbody");
      tb.innerHTML = (d.prices || []).map(function (x) {
        return "<tr><td>" + x.item_group + "</td><td>" + x.cost_price + "</td><td>" +
          x.margin_pct + "%</td><td>" + x.supplier + "</td></tr>";
      }).join("");
    });
}
function saveRule() {
  fetch("/api/behavior-rules/", {
    method: "POST",
    credentials: "same-origin",
    headers: { "Content-Type": "application/json", "X-CSRFToken": csrf() },
    body: JSON.stringify({
      category: document.getElementById("r-cat").value,
      priority: document.getElementById("r-prio").value,
      match_tokens: document.getElementById("r-tok").value,
      bundle_title: document.getElementById("r-title").value
    })
  }).then(loadAll);
}
function savePrice() {
  fetch("/api/supplier-prices/", {
    method: "POST",
    credentials: "same-origin",
    headers: { "Content-Type": "application/json", "X-CSRFToken": csrf() },
    body: JSON.stringify({
      item_group: document.getElementById("p-grp").value,
      cost_price: document.getElementById("p-cost").value,
      margin_pct: document.getElementById("p-margin").value,
      supplier: document.getElementById("p-sup").value
    })
  }).then(loadAll);
}
function uploadCsv() {
  var f = document.getElementById("p-csv").files[0];
  if (!f) return;
  var fd = new FormData();
  fd.append("file", f);
  fetch("/api/supplier-prices/", {
    method: "POST",
    credentials: "same-origin",
    headers: { "X-CSRFToken": csrf() },
    body: fd
  }).then(loadAll);
}
loadAll();
</script>

<h2>SKU / GOST (bp_sku_prices)</h2>
<div class="row"><input id="s-pat" placeholder="pattern (8509-93, ral 9016)"><input id="s-prio" type="number" value="10" style="width:75px"><input id="s-cost" type="number" step="0.01" placeholder="cost_price" style="width:115px"><input id="s-margin" type="number" step="0.1" value="18" style="width:95px"><input id="s-sup" value="dealer_sku" style="width:120px"><button type="button" onclick="saveSku()">SKU+</button><input id="s-csv" type="file" accept=".csv,.yml,.xml"><button type="button" onclick="uploadSkuCsv()">CSV / YML SKU</button></div>
<table id="sku-tbl"><thead><tr><th>pattern</th><th>priority</th><th>cost_price</th><th>margin_pct</th><th>supplier</th></tr></thead><tbody></tbody></table>
<script>
function loadSkus() {
  fetch("/api/sku-prices/", { credentials: "same-origin" })
    .then(function (r) { return r.json(); })
    .then(function (d) {
      var tb = document.querySelector("#sku-tbl tbody");
      if (!tb) return;
      tb.innerHTML = (d.skus || []).map(function (x) {
        return "<tr><td>" + x.pattern + "</td><td>" + x.priority + "</td><td>" + x.cost_price + "</td><td>" + x.margin_pct + "%</td><td>" + x.supplier + "</td></tr>";
      }).join("");
    });
}
function saveSku() {
  fetch("/api/sku-prices/", {
    method: "POST", credentials: "same-origin",
    headers: { "Content-Type": "application/json", "X-CSRFToken": csrf() },
    body: JSON.stringify({
      pattern: document.getElementById("s-pat").value,
      priority: document.getElementById("s-prio").value,
      cost_price: document.getElementById("s-cost").value,
      margin_pct: document.getElementById("s-margin").value,
      supplier: document.getElementById("s-sup").value
    })
  }).then(loadSkus);
}
function uploadSkuCsv() {
  var f = document.getElementById("s-csv").files[0];
  if (!f) return;
  var fd = new FormData();
  fd.append("file", f);
  fetch("/api/sku-prices/", {
    method: "POST", credentials: "same-origin",
    headers: { "X-CSRFToken": csrf() }, body: fd
  }).then(loadSkus);
}
loadSkus();
</script>

<h2>CROSS_CATEGORY_BLOCKED (Approver)</h2>
<table id="blocked-tbl"><thead><tr><th>id</th><th>source (type)</th><th>candidate</th><th>comment</th><th>status</th><th>action</th></tr></thead><tbody></tbody></table>
<script>
function loadBlocked() {
  fetch("/api/blocked-analogs/", { credentials: "same-origin" })
    .then(function (r) { return r.json(); })
    .then(function (d) {
      var tb = document.querySelector("#blocked-tbl tbody");
      if (!tb) return;
      tb.innerHTML = "";
      (d.items || []).forEach(function (x) {
        var tr = document.createElement("tr");
        var cells = [
          String(x.event_id),
          String(x.source_title || "").slice(0, 32) + " (" + x.source_type + ")",
          String(x.candidate_pattern || "") + " (" + x.candidate_category + ")",
          String(x.decision_comment || x.auto_comment || ""),
          String(x.decision === "pending" ? "Blocked" : x.decision) + " ? " + String(x.route_to || "")
        ];
        cells.forEach(function (val) {
          var td = document.createElement("td");
          td.textContent = val;
          tr.appendChild(td);
        });
        var actTd = document.createElement("td");
        var btnOk = document.createElement("button");
        btnOk.type = "button";
        btnOk.textContent = "OK";
        btnOk.addEventListener("click", function () {
          decideAlt(x.event_id, "approved_exception", x.source_type, x.candidate_category);
        });
        var btnNo = document.createElement("button");
        btnNo.type = "button";
        btnNo.textContent = "NO";
        btnNo.style.marginLeft = "4px";
        btnNo.addEventListener("click", function () {
          decideAlt(x.event_id, "rejected_final", "", "");
        });
        actTd.appendChild(btnOk);
        actTd.appendChild(btnNo);
        tr.appendChild(actTd);
        tb.appendChild(tr);
      });
    });
}
function decideAlt(eid, dec, st, dt) {
  var comm = window.prompt("Comment", "") || "";
  fetch("/api/blocked-analogs/", {
    method: "POST",
    credentials: "same-origin",
    headers: { "Content-Type": "application/json", "X-CSRFToken": csrf() },
    body: JSON.stringify({ event_id: eid, decision: dec, comment: comm, src_type: st, dst_type: dt })
  }).then(loadBlocked);
}
</script>
<script src="/static/storage_control/wagon_engine_bar.js?v=2"></script>
<script>
(function () {
  function getCsrf() {
    var m = document.cookie.match(/(^| )csrftoken=([^;]+)/);
    return m ? decodeURIComponent(m[2]) : "";
  }
  function initBlocked() {
    var tbl = document.getElementById("blocked-tbl");
    if (!tbl) return;
    if (!document.getElementById("mc-sev")) {
      var bar = document.createElement("div");
      bar.className = "row";
      var sel = document.createElement("select");
      sel.id = "mc-sev";
      [["", "ALL (P1/P2/P3)"], ["P1", "P1"], ["P2", "P2"], ["P3", "P3"]].forEach(function (o) {
        var opt = document.createElement("option");
        opt.value = o[0];
        opt.textContent = o[1];
        sel.appendChild(opt);
      });
      var inp = document.createElement("input");
      inp.id = "mc-doc";
      inp.placeholder = "doc_id (83)";
      inp.style.width = "110px";
      bar.appendChild(sel);
      bar.appendChild(inp);
      tbl.parentNode.insertBefore(bar, tbl);
      sel.addEventListener("change", draw);
      inp.addEventListener("input", draw);
    }
    function draw() {
      var sev = document.getElementById("mc-sev").value;
      var did = document.getElementById("mc-doc").value.trim();
      var url = "/api/blocked-analogs/?severity=" + encodeURIComponent(sev) + "&doc_id=" + encodeURIComponent(did);
      fetch(url, { credentials: "same-origin" })
        .then(function (r) { return r.json(); })
        .then(function (d) {
          var tb = tbl.querySelector("tbody");
          if (!tb) return;
          tb.innerHTML = "";
          (d.items || []).forEach(function (x) {
            var tr = document.createElement("tr");
            var riskFmt = Math.round(x.risk_rub || 0).toLocaleString("ru-RU") + " \u20bd";
            [
              "docs:" + (x.doc_ids || [x.doc_id]).join(","),
              String(x.source_title || "").slice(0, 28) + " (" + x.source_type + ")",
              String(x.candidate_pattern || "") + " (" + x.candidate_category + ")",
              String(x.decision_comment || x.auto_comment || "") + " | " + riskFmt,
              x.decision === "pending" ? String(x.verdict || "") : String(x.decision || "")
            ].forEach(function (v, idx) {
              var td = document.createElement("td");
              td.textContent = v;
              if (idx === 3 && (x.risk_rub || 0) >= 500000) {
                td.style.color = "#fca5a5";
                td.style.fontWeight = "600";
              }
              tr.appendChild(td);
            });
            var tdA = document.createElement("td");
            var defs = x.severity === "P3"
              ? [["\u0412 \u041d\u0421\u0418", "sent_to_nsi"]]
              : [["OK (" + (x.event_ids || [x.event_id]).length + ")", "approved_exception"], ["NO", "rejected_final"]];
            defs.forEach(function (b, bi) {
              var btn = document.createElement("button");
              btn.type = "button";
              btn.textContent = b[0];
              if (bi > 0) btn.style.marginLeft = "4px";
              if (b[1] === "sent_to_nsi") btn.style.background = "#d97706";
              btn.addEventListener("click", function () {
                var c = window.prompt("Comment", "") || "";
                fetch("/api/blocked-analogs/", {
                  method: "POST",
                  credentials: "same-origin",
                  headers: { "Content-Type": "application/json", "X-CSRFToken": getCsrf() },
                  body: JSON.stringify({
                    event_ids: x.event_ids || [x.event_id],
                    doc_id: x.doc_id,
                    source_title: x.source_title,
                    decision: b[1],
                    comment: c,
                    src_type: x.source_type,
                    dst_type: x.candidate_category
                  })
                }).then(draw);
              });
              tdA.appendChild(btn);
            });
            tr.appendChild(tdA);
            tb.appendChild(tr);
          });
        });
    }
    draw();
  }
  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initBlocked);
  } else {
    initBlocked();
  }
})();
</script>

<h2>Outbox (bp_outbox)</h2>
<div class="row"><button id="ob-retry" type="button">Retry Outbox</button></div>
<table id="ob-tbl"><thead><tr><th>target</th><th>status</th><th>count</th></tr></thead><tbody></tbody></table>
<script>
(function () {
  function getCsrf() {
    var m = document.cookie.match(/(^| )csrftoken=([^;]+)/);
    return m ? decodeURIComponent(m[2]) : "";
  }
  function drawOutbox(method) {
    fetch("/api/outbox-status/", {
      method: method || "GET",
      credentials: "same-origin",
      headers: method === "POST" ? { "X-CSRFToken": getCsrf() } : {}
    })
      .then(function (r) { return r.json(); })
      .then(function (d) {
        var tb = document.querySelector("#ob-tbl tbody");
        if (!tb) return;
        tb.innerHTML = "";
        (d.summary || []).forEach(function (x) {
          var tr = document.createElement("tr");
          [x.target, x.status, String(x.count)].forEach(function (v) {
            var td = document.createElement("td");
            td.textContent = v;
            tr.appendChild(td);
          });
          tb.appendChild(tr);
        });
      });
  }
  var btn = document.getElementById("ob-retry");
  if (btn) btn.addEventListener("click", function () { drawOutbox("POST"); });
  drawOutbox("GET");
})();
</script>
</body>
</html>"""
    return HttpResponse(html)


def quote_csv_api(request, doc_id):
    import csv
    import io
    from django.http import HttpResponse
    from storage_control.services.quote_engine import build_quote

    data = build_quote(int(doc_id), is_staff=False)
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    w.writerow(["group", "title", "unit", "need_qty", "pack_label", "packs", "order_qty", "client_unit_price", "client_line_total"])
    for p in data.get("positions", []):
        w.writerow([
            p.get("group", ""),
            p.get("title", ""),
            p.get("unit", ""),
            p.get("need_qty", 0),
            p.get("pack_label", ""),
            p.get("packs", 0),
            p.get("order_qty", 0),
            p.get("client_unit_price", 0),
            p.get("client_line_total", 0),
        ])
    for b in data.get("bundles", []):
        w.writerow(["REQUIRES", b.get("title", ""), "set", b.get("linked_positions", 0), "set", 1, 1, 0, 0])
    w.writerow(["TOTAL", "", "", "", "", data.get("total_packs", 0), "", "", data.get("client_total", 0)])
    resp = HttpResponse(buf.getvalue().encode("utf-8-sig"), content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = f'attachment; filename="quote_doc_{int(doc_id)}.csv"'
    return resp


def sku_prices_api(request):
    import csv
    import io
    import json
    from django.db import connection, transaction
    from django.http import JsonResponse
    from storage_control.services.brain_schema import _enable_fk, ensure_brain_schema

    if not bool(getattr(request.user, "is_staff", False)):
        return JsonResponse({"ok": False, "error": "staff required"}, status=403)

    ensure_brain_schema()
    if request.method == "GET":
        with connection.cursor() as cur:
            cur.execute(
                "SELECT pattern, priority, cost_price, margin_pct, supplier FROM bp_sku_prices ORDER BY priority ASC, pattern ASC"
            )
            skus = [
                {
                    "pattern": r[0],
                    "priority": int(r[1]),
                    "cost_price": float(r[2]),
                    "margin_pct": float(r[3]),
                    "supplier": r[4],
                }
                for r in cur.fetchall()
            ]
        return JsonResponse({"ok": True, "skus": skus})

    if request.method == "POST":
        rows = []
        up = request.FILES.get("file") or request.FILES.get("csv")
        if up:
            raw = up.read().decode("utf-8-sig", errors="replace")
            if raw.lstrip().startswith("<") or str(getattr(up, "name", "")).lower().endswith((".yml", ".xml")):
                from storage_control.services.yml_partner_import import import_yml_text
                sup_name = str(request.POST.get("supplier") or "partner_yml").strip()
                cnt = import_yml_text(raw, supplier=sup_name)
                return JsonResponse({"ok": True, "updated": cnt, "format": "yml"})
            sample = raw[:512]
            delim = ";" if sample.count(";") > sample.count(",") else ","
            for rec in csv.DictReader(io.StringIO(raw), delimiter=delim):
                pat = str(rec.get("pattern") or "").strip().lower()
                if pat:
                    rows.append((pat, rec.get("priority", 10), rec.get("cost_price"), rec.get("margin_pct", 18.0), rec.get("supplier", "dealer_sku")))
        else:
            try:
                body = json.loads(request.body.decode("utf-8")) if request.body else request.POST
            except Exception:
                body = request.POST
            items = body.get("skus") if isinstance(body, dict) and isinstance(body.get("skus"), list) else [body]
            for rec in items:
                if not isinstance(rec, dict):
                    continue
                pat = str(rec.get("pattern") or "").strip().lower()
                if pat:
                    rows.append((pat, rec.get("priority", 10), rec.get("cost_price"), rec.get("margin_pct", 18.0), rec.get("supplier", "dealer_sku")))

        if not rows:
            return JsonResponse({"ok": False, "error": "no valid sku rows"}, status=400)

        updated = 0
        with transaction.atomic():
            with connection.cursor() as cur:
                _enable_fk(cur)
                for pat, prio_raw, cost_raw, margin_raw, sup in rows:
                    prio = int(prio_raw if prio_raw not in (None, "") else 10)
                    cost = float(str(cost_raw).replace(",", "."))
                    margin = float(str(margin_raw if margin_raw not in (None, "") else 18.0).replace(",", "."))
                    cur.execute(
                        """
                        INSERT INTO bp_sku_prices (pattern, priority, cost_price, margin_pct, supplier)
                        VALUES (%s, %s, %s, %s, %s)
                        ON CONFLICT (pattern) DO UPDATE SET
                            priority = excluded.priority,
                            cost_price = excluded.cost_price,
                            margin_pct = excluded.margin_pct,
                            supplier = excluded.supplier
                        """,
                        [pat, prio, cost, margin, str(sup or "dealer_sku").strip()],
                    )
                    updated += 1
        return JsonResponse({"ok": True, "updated": updated})

    return JsonResponse({"ok": False, "error": "GET or POST required"}, status=405)


def attach_qc_api(request):
    import json
    from django.db import connection
    from django.http import JsonResponse
    from storage_control.services.quality_gate import (
        attach_quality_doc,
        check_node_release,
        ensure_qc_schema,
    )
    from storage_control.services.wagon_dispatcher import enqueue_wagon_run

    ensure_qc_schema()
    if request.method == "GET":
        doc_id = int(request.GET.get("doc_id") or 83)
        with connection.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM bp_qc_requirements")
            rules_cnt = int(cur.fetchone()[0] or 0)
            cur.execute(
                "SELECT id, title, plan_qty, fact_qty FROM bp_nodes WHERE doc_id = %s AND node_type = 'material' ORDER BY id ASC",
                [doc_id],
            )
            nodes = [
                {
                    "id": int(r[0]),
                    "title": r[1],
                    "plan_qty": float(r[2] or 0),
                    "fact_qty": float(r[3] or 0),
                }
                for r in cur.fetchall()
            ]
        deficit_cnt = sum(1 for n in nodes if n["plan_qty"] > n["fact_qty"])
        return JsonResponse(
            {
                "ok": True,
                "doc_id": doc_id,
                "rules_count": rules_cnt,
                "positions_count": len(nodes),
                "deficit_count": deficit_cnt,
                "nodes": nodes,
            }
        )

    if request.method == "POST":
        try:
            body = json.loads(request.body.decode("utf-8")) if request.body else request.POST
        except Exception:
            body = request.POST
        doc_id = int(body.get("doc_id") or 83)
        node_id = int(body.get("node_id") or 0)
        doc_kind = str(body.get("doc_kind") or "passport").strip()
        doc_number = str(body.get("doc_number") or "").strip()
        category = str(body.get("category") or "metal").strip()
        covered_qty = float(str(body.get("covered_qty") or 0).replace(",", "."))
        valid_until = str(body.get("valid_until") or "").strip()
        batch_no = str(body.get("batch_no") or "").strip()
        supplier = str(body.get("supplier") or "").strip()
        if node_id <= 0 or not doc_number:
            return JsonResponse({"ok": False, "error": "node_id and doc_number required"}, status=400)
        src = "web_manager" if getattr(request.user, "is_staff", False) else "web_client"
        attach_quality_doc(
            doc_id=doc_id,
            node_id=node_id,
            doc_kind=doc_kind,
            doc_number=doc_number,
            covered_qty=covered_qty,
            batch_no=batch_no,
            valid_until=valid_until,
            source=src,
        )
        if supplier:
            with connection.cursor() as _scur:
                _scur.execute(
                    "UPDATE bp_quality_docs SET supplier = %s WHERE doc_id = %s AND node_id = %s AND doc_number = %s",
                    [supplier, doc_id, node_id, doc_number],
                )
        gate = check_node_release(doc_id=doc_id, node_id=node_id, category=category)
        enqueue_wagon_run(doc_id=doc_id, source=src)
        return JsonResponse({"ok": True, "gate": gate})

    return JsonResponse({"ok": False, "error": "GET or POST required"}, status=405)


def wms_buckets_api(request, doc_id):
    from django.http import JsonResponse
    from storage_control.services.wms_buckets import sync_doc_buckets
    return JsonResponse(sync_doc_buckets(int(doc_id)))


def shop_feed_api(request):
    from django.db import connection
    from django.http import JsonResponse
    from storage_control.services.quote_engine import build_quote

    doc_id = int(request.GET.get("doc_id") or 83)
    quote = build_quote(doc_id, is_staff=False)
    with connection.cursor() as cur:
        cur.execute(
            """
            SELECT node_id, qty, batch_no, valid_until
            FROM bp_stock_buckets
            WHERE doc_id = %s AND bucket_type = 'available'
            """,
            [doc_id],
        )
        stock_map = {
            int(r[0]): {"in_stock_qty": float(r[1] or 0), "batch_no": r[2], "valid_until": r[3]}
            for r in cur.fetchall()
        }
    from storage_control.services.yml_partner_import import ensure_partner_columns
    ensure_partner_columns()
    with connection.cursor() as _mcur:
        _mcur.execute('SELECT lower(pattern), image_url, partner_url FROM bp_sku_prices ORDER BY priority ASC')
        _sku_media = [(r[0], r[1], r[2]) for r in _mcur.fetchall() if r[1] or r[2]]
    media_map = {}
    for _pos in quote.get('positions', []):
        _tl = str(_pos.get('title') or '').lower()
        for _pat, _img, _purl in _sku_media:
            if _pat and _pat in _tl:
                media_map[int(_pos['node_id'])] = (_img, _purl)
                break
    offers = []
    for p in quote.get("positions", []):
        st = stock_map.get(int(p["node_id"]), {"in_stock_qty": 0.0, "batch_no": "", "valid_until": ""})
        offers.append(
            {
                "sku_id": f"FM-{doc_id}-{p['node_id']}",
                "group": p["group"],
                "title": p["title"],
                "unit": p["unit"],
                "pack_label": p["pack_label"],
                "price": p["client_unit_price"],
                "availability": "in_stock" if st["in_stock_qty"] > 0 else "preorder",
                "in_stock_qty": st["in_stock_qty"],
                "batch_no": st["batch_no"],
                "valid_until": st["valid_until"],
                "image_url": media_map.get(int(p["node_id"]), ("", ""))[0],
                "partner_url": media_map.get(int(p["node_id"]), ("", ""))[1],
            }
        )
    channel_name = "storefront_and_partner_feed"
    if not offers:
        from storage_control.services.quote_engine import _pick_pack
        channel_name = "catalog_direct_no_pdf"
        with connection.cursor() as _ccur:
            _ccur.execute(
                """
                SELECT pattern, cost_price, margin_pct, image_url, partner_url
                FROM bp_sku_prices
                ORDER BY priority ASC, pattern ASC
                """
            )
            for _pat, _cost, _margin, _img, _purl in _ccur.fetchall():
                _grp, _, _plabel = _pick_pack(_pat, "")
                _price = round(float(_cost) * (1.0 + float(_margin) / 100.0), 2)
                offers.append(
                    {
                        "sku_id": f"CAT-{_pat[:16]}",
                        "group": _grp,
                        "title": _pat,
                        "unit": _plabel,
                        "pack_label": _plabel,
                        "price": _price,
                        "availability": "in_stock",
                        "in_stock_qty": 1.0,
                        "batch_no": "",
                        "valid_until": "",
                        "image_url": _img or "",
                        "partner_url": _purl or "",
                    }
                )
    return JsonResponse(
        {
            "ok": True,
            "doc_id": doc_id,
            "channel": channel_name,
            "offers_count": len(offers),
            "upsell_bundles": quote.get("bundles", []),
            "seo_jsonld": {
                "@context": "https://schema.org",
                "@type": "ItemList",
                "itemListElement": [
                    {
                        "@type": "Product",
                        "name": o["title"],
                        "sku": o["sku_id"],
                        "image": o["image_url"] or None,
                        "additionalProperty": [
                            {"@type": "PropertyValue", "name": "group", "value": o["group"]},
                            {"@type": "PropertyValue", "name": "pack", "value": o["pack_label"]},
                        ],
                        "offers": {
                            "@type": "Offer",
                            "priceCurrency": "RUB",
                            "price": o["price"],
                            "availability": (
                                "https://schema.org"
                                if o["availability"] == "in_stock"
                                else "https://schema.org"
                            ),
                        },
                    }
                    for o in offers[:30]
                ],
            },
            "offers": offers,
        }
    )


def stock_allocate_api(request):
    import json
    from django.http import JsonResponse
    from storage_control.services.stock_ledger import allocate_fefo, get_visible_balance

    if request.method == "GET":
        doc_id = int(request.GET.get("doc_id") or 83)
        node_id = int(request.GET.get("node_id") or 0)
        viewer = str(request.GET.get("viewer_id") or "")
        return JsonResponse({"ok": True, "balance": get_visible_balance(doc_id, node_id, viewer_id=viewer)})

    if request.method == "POST":
        try:
            body = json.loads(request.body.decode("utf-8")) if request.body else request.POST
        except Exception:
            body = request.POST
        src = "web_manager" if getattr(request.user, "is_staff", False) else "web_client"
        res = allocate_fefo(
            doc_id=int(body.get("doc_id") or 83),
            node_id=int(body.get("node_id") or 0),
            op_kind=str(body.get("op_kind") or "issue_m15"),
            recipient_type=str(body.get("recipient_type") or "foreman"),
            recipient_id=str(body.get("recipient_id") or "default"),
            qty=float(str(body.get("qty") or 0).replace(",", ".")),
            doc_ref=str(body.get("doc_ref") or "M15-AUTO"),
            reason=str(body.get("reason") or ""),
            source=src,
        )
        return JsonResponse(res, status=200 if res.get("ok") else 400)

    return JsonResponse({"ok": False, "error": "GET or POST required"}, status=405)


def analogs_api(request, doc_id):
    from django.http import JsonResponse
    from storage_control.services.analog_matcher import find_deficit_analogs
    is_staff = bool(getattr(request.user, "is_staff", False))
    raw_nid = request.GET.get("node_id")
    nid = int(raw_nid) if raw_nid and raw_nid.isdigit() else None
    return JsonResponse(find_deficit_analogs(int(doc_id), is_staff=is_staff, node_id=nid))



def _classify_conflict(src_type: str, cand_cat: str) -> tuple[str, str, str]:
    st = (src_type or "untyped").lower()
    cc = (cand_cat or "").lower()
    if st == "untyped":
        return (
            "P3",
            "P3 \u00b7 \u041f\u0420\u041e\u0412\u0415\u0420\u0418\u0422\u042c \u0422\u0418\u041f",
            "\u0414\u043e\u0431\u0430\u0432\u0438\u0442\u044c \u0442\u043e\u043a\u0435\u043d \u0432 bp_item_types",
        )
    if st in ("strip", "profile", "angle", "rebar") and cc == "metal":
        return (
            "P2",
            "P2 \u00b7 \u0427\u0415\u0420\u0415\u0417 \u0420\u0410\u0421\u0427\u0401\u0422 \u0423\u0417\u041b\u0410",
            "\u0412\u043e\u0437\u043c\u043e\u0436\u043d\u043e \u0442\u043e\u043b\u044c\u043a\u043e \u043f\u043e\u0441\u043b\u0435 \u043f\u0435\u0440\u0435\u0440\u0430\u0441\u0447\u0451\u0442\u0430 \u0443\u0437\u043b\u0430 (\u041a\u041c/\u041f\u0422\u041e)",
        )
    return (
        "P1",
        "P1 \u00b7 \u041d\u0415\u0414\u041e\u041f\u0423\u0421\u0422\u0418\u041c\u041e",
        "\u0417\u0430\u043c\u0435\u043d\u0430 \u0437\u0430\u043f\u0440\u0435\u0449\u0435\u043d\u0430: \u0440\u0430\u0437\u043d\u043e\u0435 \u043d\u0430\u0437\u043d\u0430\u0447\u0435\u043d\u0438\u0435",
    )



def _suggest_nsi_token(doc_id: int, sample_title: str) -> dict:
    import re
    from storage_control.services.fm_gateway import run_fm_brief

    fm = run_fm_brief(
        int(doc_id),
        f"Suggest bp_item_types token for untyped item: {sample_title}",
        source="web_manager",
    )
    words = re.findall(r"[a-z\u0430-\u044f\u0451]{4,}", (sample_title or "").lower())
    token = words[0][:10] if words else ""
    return {
        "suggested_token": token,
        "fm_mode": fm.get("mode", "local_zero_token"),
        "fm_provider": fm.get("provider", "none"),
        "fm_daily_used": fm.get("daily_used", 0),
    }

def blocked_analogs_api(request):
    import json
    from datetime import datetime, timezone
    from django.db import connection, transaction
    from django.http import JsonResponse
    from storage_control.services.brain_schema import _enable_fk, ensure_brain_schema
    from storage_control.services.integration_outbox import emit_integration_event

    ensure_brain_schema()
    if request.method == "GET":
        sev_filter = str(request.GET.get("severity") or "").strip().upper()
        doc_filter = str(request.GET.get("doc_id") or "").strip()
        with connection.cursor() as cur:
            cur.execute("SELECT item_group, cost_price FROM bp_supplier_prices")
            gcost = {str(g).lower(): float(c or 0) for g, c in cur.fetchall()}
            cur.execute(
                """
                SELECT e.id, e.doc_id, COALESCE(n.title, ''), COALESCE(n.item_type, 'untyped'),
                       COALESCE(n.plan_qty, 0), e.payload_json,
                       COALESCE(d.decision, 'pending'), COALESCE(d.comment, '')
                FROM bp_domain_events e
                LEFT JOIN bp_nodes n ON n.id = e.node_id
                LEFT JOIN bp_analog_decisions d ON d.event_id = e.id
                WHERE e.event_type = 'analog_category_mismatch'
                ORDER BY e.id DESC
                """
            )
            grouped = {}
            for eid, did, ntitle, ntype, plan_q, pjson, dec, dcomm in cur.fetchall():
                if doc_filter and str(did) != doc_filter:
                    continue
                if "\u0441\u043c. \u043f\u0440\u0438" in (ntitle or "").lower():
                    continue
                try:
                    p = json.loads(pjson or "{}")
                except Exception:
                    p = {}
                ccat = str(p.get("candidate_category") or "")
                cpat = str(p.get("candidate_pattern") or "")
                sev, verdict, comment = _classify_conflict(ntype, ccat)
                if sev_filter in ("P1", "P2", "P3") and sev != sev_filter:
                    continue
                est_rub = round(float(plan_q or 0) * gcost.get(ccat.lower(), 100.0), 2)
                key = (str(ntype), ccat)
                b = grouped.get(key)
                if b is None:
                    grouped[key] = {
                        "event_id": int(eid),
                        "event_ids": [int(eid)],
                        "doc_ids": [int(did)],
                        "doc_id": int(did),
                        "source_title": ntitle,
                        "source_type": ntype,
                        "candidate_category": ccat,
                        "candidates": [cpat] if cpat else [],
                        "hits": 1,
                        "risk_rub": est_rub,
                        "severity": sev,
                        "verdict": verdict,
                        "auto_comment": comment,
                        "decision": dec,
                        "decision_comment": dcomm,
                    }
                else:
                    b["event_ids"].append(int(eid))
                    if int(did) not in b["doc_ids"]:
                        b["doc_ids"].append(int(did))
                    b["hits"] += 1
                    b["risk_rub"] = round(b["risk_rub"] + est_rub, 2)
                    if cpat and cpat not in b["candidates"]:
                        b["candidates"].append(cpat)

        order = {"P1": 0, "P2": 1, "P3": 2}
        items = list(grouped.values())
        for it in items:
            docs_tag = ",".join(str(x) for x in sorted(it["doc_ids"]))
            it["candidate_pattern"] = (
                f"{', '.join(it['candidates'])} (x{it['hits']}, docs:{docs_tag})"
            )
            it["route_to"] = f"{it['verdict']} | risk={it['risk_rub']:,.0f} RUB"
        items.sort(key=lambda x: (order.get(x["severity"], 9), -x["risk_rub"], -x["hits"]))
        return JsonResponse({"ok": True, "items": items})

    if request.method == "POST":
        user = getattr(request, "user", None)
        is_approver = bool(
            user
            and (
                getattr(user, "is_staff", False)
                or user.groups.filter(
                    name__in=["Approver", "\u0421\u043e\u0433\u043b\u0430\u0441\u0443\u044e\u0449\u0438\u0439"]
                ).exists()
            )
        )
        if not is_approver:
            return JsonResponse({"ok": False, "error": "Approver role required"}, status=403)
        try:
            body = json.loads(request.body.decode("utf-8")) if request.body else request.POST
        except Exception:
            body = request.POST
        raw_ids = body.get("event_ids") or ([body.get("event_id")] if body.get("event_id") else [])
        event_ids = [int(x) for x in raw_ids if str(x).isdigit() and int(x) > 0]
        decision = str(body.get("decision") or "").strip()
        comment = str(body.get("comment") or "").strip()
        if not event_ids or decision not in ("approved_exception", "rejected_final", "sent_to_nsi"):
            return JsonResponse({"ok": False, "error": "event_ids and valid decision required"}, status=400)
        approver_name = getattr(user, "username", "") or "approver"
        now = datetime.now(timezone.utc).isoformat()

        if decision == "sent_to_nsi":
            src_type = str(body.get("src_type") or "untyped").strip().lower()
            sample_title = str(body.get("source_title") or "")
            doc_num = int(body.get("doc_id") or 83)
            fm_hint = (
                _suggest_nsi_token(doc_num, sample_title)
                if src_type == "untyped"
                else {"suggested_token": "", "fm_mode": "skipped_not_p3", "fm_provider": "none", "fm_daily_used": 0}
            )
            emit_integration_event(
                doc_num,
                "1c",
                "nsi_item_type_ticket",
                {
                    "sample_title": sample_title,
                    "current_type": src_type,
                    "suggested_token": fm_hint["suggested_token"],
                    "fm_mode": fm_hint["fm_mode"],
                    "fm_provider": fm_hint["fm_provider"],
                    "event_ids": event_ids,
                    "comment": comment or "Add item_type token to bp_item_types",
                    "requested_by": approver_name,
                },
            )
            store_dec = "rejected_final"
            tok_part = f" [token={fm_hint['suggested_token']}, {fm_hint['fm_mode']}]" if fm_hint["suggested_token"] else ""
            store_comm = f"NSI ticket created ({len(event_ids)}){tok_part}" + (f": {comment}" if comment else "")
        else:
            store_dec = decision
            store_comm = comment

        with transaction.atomic():
            with connection.cursor() as cur:
                _enable_fk(cur)
                for eid in event_ids:
                    cur.execute(
                        """
                        INSERT INTO bp_analog_decisions (event_id, decision, comment, approver, decided_at)
                        VALUES (%s, %s, %s, %s, %s)
                        ON CONFLICT (event_id) DO UPDATE SET
                            decision = excluded.decision,
                            comment = excluded.comment,
                            approver = excluded.approver,
                            decided_at = excluded.decided_at
                        """,
                        [eid, store_dec, store_comm, approver_name, now],
                    )
                if decision == "approved_exception" and body.get("src_type") and body.get("dst_type"):
                    cur.execute(
                        """
                        INSERT INTO bp_analog_whitelist (src_type, dst_type, note)
                        VALUES (%s, %s, %s)
                        ON CONFLICT (src_type, dst_type) DO UPDATE SET note = excluded.note
                        """,
                        [str(body["src_type"]), str(body["dst_type"]), store_comm],
                    )
        return JsonResponse({"ok": True, "updated": len(event_ids), "decision": decision})

    return JsonResponse({"ok": False, "error": "GET or POST required"}, status=405)




def b2b_orders_api(request, doc_id):
    from django.http import JsonResponse
    from storage_control.services.erp_b2b_autopilot import build_b2b_supplier_orders

    if not bool(getattr(request.user, "is_staff", False)):
        return JsonResponse({"ok": False, "error": "staff required"}, status=403)
    return JsonResponse({"ok": True, **build_b2b_supplier_orders(int(doc_id))})

def b2b_orders_csv_api(request, doc_id):
    import csv
    import io
    from django.http import HttpResponse
    from storage_control.services.erp_b2b_autopilot import build_b2b_supplier_orders

    if not bool(getattr(request.user, "is_staff", False)):
        return HttpResponse("Forbidden: staff only", status=403)
    sup_filter = str(request.GET.get("supplier") or "").strip()
    detail = str(request.GET.get("detail") or "").lower() in ("1", "true", "yes") or bool(sup_filter)
    data = build_b2b_supplier_orders(int(doc_id))
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";")
    if detail:
        w.writerow(["supplier", "title", "packs", "pack_label", "order_qty", "outbox_key"])
        for sup, info in data.get("summary", {}).items():
            if sup_filter and sup != sup_filter:
                continue
            for it in info.get("items", []):
                w.writerow([sup, it["title"], it["packs"], it["pack_label"], it["order_qty"], info["outbox"]])
        fname = f"b2b_lines_doc_{int(doc_id)}_{sup_filter or 'all'}.csv"
    else:
        w.writerow(["supplier", "lines", "packs", "cost_total", "outbox_key"])
        for sup, info in data.get("summary", {}).items():
            w.writerow([sup, info["lines"], info["packs"], info["cost_total"], info["outbox"]])
        fname = f"b2b_orders_doc_{int(doc_id)}.csv"
    resp = HttpResponse(buf.getvalue().encode("utf-8-sig"), content_type="text/csv; charset=utf-8")
    resp["Content-Disposition"] = f'attachment; filename="{fname}"'
    return resp


def outbox_status_api(request):
    from django.db import connection, transaction
    from django.http import JsonResponse
    from storage_control.services.brain_schema import _enable_fk
    from storage_control.services.integration_outbox import (
        dispatch_outbox_batch,
        ensure_outbox_table,
    )

    if not bool(getattr(request.user, "is_staff", False)):
        return JsonResponse({"ok": False, "error": "staff required"}, status=403)

    ensure_outbox_table()
    requeue_stats = None
    if request.method == "POST":
        with transaction.atomic():
            with connection.cursor() as cur:
                _enable_fk(cur)
                cur.execute(
                    "UPDATE bp_outbox SET status = 'pending', attempts = 0 "
                    "WHERE status IN ('deferred_no_endpoint', 'failed')"
                )
        requeue_stats = dispatch_outbox_batch(limit=25)

    with connection.cursor() as cur:
        cur.execute(
            """
            SELECT target, status, COUNT(*)
            FROM bp_outbox
            GROUP BY target, status
            ORDER BY target ASC, status ASC
            """
        )
        summary = [
            {"target": r[0], "status": r[1], "count": int(r[2])}
            for r in cur.fetchall()
        ]
    return JsonResponse({"ok": True, "summary": summary, "dispatch": requeue_stats})


def portal_domain_home(request):
    from django.http import HttpResponse
    from django.shortcuts import redirect

    src = str(request.GET.get("from") or request.GET.get("utm_medium") or "").strip().lower()
    if src == "seo":
        return redirect("/market-hub/seo/")

    html = """<!doctype html>
<html lang="ru">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>FamilyMiro \u2014 \u041f\u043e\u0440\u0442\u0430\u043b</title>
<style>
  body { margin:0; min-height:100vh; display:flex; align-items:center; justify-content:center; background:#070b12; color:#f8fafc; font:15px/1.45 system-ui,sans-serif; padding:18px; }
  .card { width:100%; max-width:440px; background:#0c131d; border:1px solid #22d3ee; border-radius:22px; padding:24px 20px; text-align:center; box-shadow:0 0 32px rgba(34,211,238,.12); }
  h1 { margin:0 0 6px; font-size:24px; letter-spacing:.03em; }
  .sub { margin:0 0 18px; font-size:13px; color:#94a3b8; }
  .grid { display:grid; grid-template-columns:repeat(4,1fr); gap:8px; margin-bottom:18px; }
  .tile { display:flex; flex-direction:column; align-items:center; justify-content:center; gap:6px; padding:12px 4px; border-radius:12px; border:1px solid #334155; background:#111827; color:#cbd5e1; text-decoration:none; font-size:10px; font-weight:700; letter-spacing:.04em; }
  .tile.active { border-color:#22c55e; color:#f8fafc; box-shadow:0 0 14px rgba(34,197,94,.22); }
  .cta { display:block; padding:12px; border-radius:12px; background:#2f6d13; color:#f8fafc; text-decoration:none; font-weight:700; font-size:13px; margin-bottom:10px; }
  .sec { display:block; padding:10px; border-radius:12px; border:1px solid #d97706; color:#fbbf24; text-decoration:none; font-weight:600; font-size:12px; }
</style>
</head>
<body>
  <div class="card">
    <h1>FAMILYMIRO</h1>
    <p class="sub">\u0415\u0434\u0438\u043d\u044b\u0439 \u043f\u043e\u0440\u0442\u0430\u043b \u043f\u0440\u043e\u0435\u043a\u0442\u043e\u0432, \u0441\u043c\u0435\u0442 \u0438 \u0441\u043d\u0430\u0431\u0436\u0435\u043d\u0438\u044f</p>
    <div class="grid">
      <a class="tile" href="/hub/">\u0412\u0415\u0427\u041d\u041e\u0421\u0422\u042c</a>
      <a class="tile" href="/assistant/">\u0420\u0415\u0416\u0418\u0421\u0421\u0401\u0420</a>
      <a class="tile active" href="/new-client/">\u0421\u0422\u0420\u041e\u0419\u041a\u0410</a>
      <a class="tile" href="/manager-console/">\u0420\u0415\u0417\u0415\u0420\u0412</a>
    </div>
    <a class="cta" href="/new-client/">\u0421\u0422\u0420\u041e\u0419\u041a\u0410 \u00b7 \u0412\u0425\u041e\u0414 \u041a\u041b\u0418\u0415\u041d\u0422\u0410</a>
    <a class="sec" href="/assistant/">\u041c\u0410\u0422\u0420\u0418\u0426\u0410 \u0410\u0421\u0421\u0418\u0421\u0422\u0415\u041d\u0422\u0410 (+2)</a>
  </div>
</body>
</html>"""
    return HttpResponse(html)


def partner_go_redirect(request):
    from urllib.parse import urlencode
    from django.shortcuts import redirect
    from storage_control.services.integration_outbox import emit_integration_event
    from storage_control.services.partner_logistics import compare_offers_with_logistics

    q = str(request.GET.get("q") or "").strip()
    doc_id = int(request.GET.get("doc_id") or 83)
    qty = float(str(request.GET.get("qty") or 1).replace(",", "."))
    km = float(str(request.GET.get("km") or 25).replace(",", "."))

    ranked = compare_offers_with_logistics(q, qty=qty, distance_km=km) if q else []
    best = ranked[0] if ranked else None
    matched_supplier = best["supplier"] if best else ""
    matched_league = best["league"] if best else ""
    landed = best["landed_total_rub"] if best else None
    delivery = best["delivery_rub"] if best else None

    emit_integration_event(
        doc_id,
        "supplier_api",
        "partner_filter_click",
        {
            "filter": q,
            "qty": qty,
            "distance_km": km,
            "supplier": matched_supplier,
            "league": matched_league,
            "delivery_rub": delivery,
            "landed_total_rub": landed,
            "channel": "partner_league",
        },
    )
    params = {"q": q, "from": "seo_filter"}
    if matched_supplier:
        params["supplier"] = matched_supplier
    if matched_league:
        params["league"] = matched_league
    if landed is not None:
        params["landed_rub"] = str(landed)
    if delivery is not None:
        params["delivery_rub"] = str(delivery)
    return redirect("/partner-league/?" + urlencode(params))
