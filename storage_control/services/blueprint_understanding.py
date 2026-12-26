from dataclasses import dataclass, field, asdict
import re
from storage_control.services.turtle_geometry_auditor import audit_building_geometry

def extract_note_attributes(text: str) -> dict:
    a = {}
    m = re.search(r"RAL\s*\d{4}", text, re.I)
    if m: a["ral"] = m.group(0).upper()
    if "порог" in text.lower(): a["threshold"] = "Порог по СП 59.13330"
    if "доводчик" in text.lower(): a["closer"] = "Доводчик по ФЗ-123"
    return a

@dataclass
class UnderstoodElement:
    mark: str
    name: str
    category: str
    gost_or_norm: str
    dimensions: str
    qty: float
    unit: str
    fire_class: str = "Стандарт"
    ral_color: str = ""
    engineering_notes: dict = field(default_factory=dict)
    confidence: float = 0.95

@dataclass
class BlueprintUnderstandingPacket:
    source_name: str
    scale: str
    overall_confidence: float
    geometry_verdict: str
    exact_floor_m2: float
    exact_walls_m2: float
    slopes_lm: float
    unique_elements_count: int
    elements: list[UnderstoodElement] = field(default_factory=list)
    clarifying_questions: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)

def build_understanding_packet(
    raw_lines: list[str],
    source_name: str = "Чертёж РД / Смета",
    scale: str = "1:100",
    claimed_floor: float = 90.0,
    claimed_walls: float = 270.0,
    height: float = 2.85,
) -> BlueprintUnderstandingPacket:
    notes_pool = {}
    elements: list[UnderstoodElement] = []
    seen_keys = set()
    questions: list[str] = []

    for line in raw_lines:
        clean = re.sub(r"^\[#[^\]]+\]\s*", "", re.sub(r"\s+", " ", (line or "")).strip())
        if not clean or len(clean) < 5:
            continue
        low = clean.lower()
        if any(k in low for k in ("ral ", "порогом", "доводчик", "см. эскиз")) and "гост" not in low:
            notes_pool.update(extract_note_attributes(clean))
            continue

        # Ignore year tails like "2016" or "2018" when detecting item marks (Д-7.2, ПР-19, ДПС-01)
        m_mark = re.search(r"\b([А-ЯA-Z]{1,3}-\d{1,3}(?:\.\d+)?)\b", clean)
        m_gost = re.search(r"(ГОСТ[^\s]*(?:\s+Р)?\s*[\d-]+)", clean, re.I)
        m_dim = re.search(r"(\d{3,4}[xх×]\d{3,4})", clean, re.I)
        m_ei = re.search(r"(EI\s*\d{2,3})", clean, re.I)
        m_tail = re.search(r"\b\d{3,4}\s+\d{3,4}\s+(\d{1,3})(?:\s+\d{1,3}){3,}\b", clean)

        qty = 1.0
        conf = 0.95
        if m_tail:
            qty = float(m_tail.group(1))
            clean_title = re.sub(r"\s+", " ", clean[:m_tail.start()]).strip()
        else:
            clean_title = clean
            m_q = re.search(r"(\d+(?:[.,]\d+)?)\s*(?:шт|м2|м²|п\.м\.)", low)
            if m_q:
                qty = float(m_q.group(1).replace(",", "."))
            else:
                conf = 0.78

        dedup_key = clean_title[:55].lower()
        if dedup_key in seen_keys:
            continue
        seen_keys.add(dedup_key)

        is_door = any(w in low for w in ("дверь", "дпс", "ei60", "люк"))
        mark_val = m_mark.group(1) if m_mark else f"ПОЗ-{len(elements)+1}"
        el = UnderstoodElement(
            mark=mark_val,
            name=clean_title[:110],
            category="Противопожарная преграда / Дверь" if is_door else "Отделка / Конструкция",
            gost_or_norm=m_gost.group(1) if m_gost else "По ведомости РД",
            dimensions=m_dim.group(1) if m_dim else "По чертежу",
            qty=qty,
            unit="шт." if is_door else "м2",
            fire_class=m_ei.group(1).upper() if m_ei else ("EI60" if is_door else "Стандарт"),
            ral_color=notes_pool.get("ral", ""),
            engineering_notes=dict(notes_pool) if is_door else {},
            confidence=conf,
        )
        elements.append(el)

    geo = audit_building_geometry(claimed_floor_m2=claimed_floor, claimed_walls_m2=claimed_walls, ceiling_height_m=height)
    ex = geo["turtle_exact"]
    if geo["verdict"] == "HUMAN_ERROR_CORRECTED":
        questions.append(
            f"Расхождение площадей: заявлено {claimed_floor} м² пола / {claimed_walls} м² стен, "
            f"по геометрии комнат выходит {ex['floor_m2']} м² пола / {ex['walls_net_m2']} м² стен. Подтвердите доп. помещения."
        )

    avg_conf = round(sum(e.confidence for e in elements) / len(elements), 2) if elements else 0.90
    return BlueprintUnderstandingPacket(
        source_name=source_name,
        scale=scale,
        overall_confidence=avg_conf,
        geometry_verdict=geo["verdict"],
        exact_floor_m2=ex["floor_m2"],
        exact_walls_m2=ex["walls_net_m2"],
        slopes_lm=ex["slopes_lm"],
        unique_elements_count=len(elements),
        elements=elements,
        clarifying_questions=questions,
    )
