import math, re

JUNK_PATTERNS = re.compile(
    r'(взам\.\s*инв|1\.13130|путях\s+эвакуации|допустимая\s+нагрузка|нагрузка\s+на\s+полку|корзина\s*-\s*не\s+менее|размеры\s+водосборного|гкал/ч|;g=|расход\s+воздуха|высота\s+шахты|монтажный\s+крюк)',
    re.I,
)
BARE_UNITS = {"п.м.", "п.м", "м", "м2", "м3", "шт.", "шт", "кг", "т", "л"}

def sanitize_spec_item(raw_name: str, qty: float, unit: str) -> tuple[bool, str, float, str]:
    nm = (raw_name or "").strip()
    u = (unit or "шт.").strip()
    q = float(qty or 0.0)
    if not nm or nm.lower() in BARE_UNITS or JUNK_PATTERNS.search(nm):
        return False, "", 0.0, u
    if nm.endswith(" 0,") or nm.endswith("/") or re.match(r"^[0-9]+-[0-9]+-[0-9]+[^0-9\s]", nm):
        return False, "", 0.0, u
    if "диапазон измерения" in nm.lower():
        return False, "", 0.0, u
    nm = re.sub(r'^Поз\.ОбозначениеНаименованиеКол\.Прим\.\s*\S*\s*', '', nm)
    nm = re.sub(r'^Приборы и средства автоматизации\s*', '', nm)
    nm = re.sub(r"^123456[ХX]Т[0-9\-]+\s*", "", nm)
    nm = re.sub(r"^[0-9]+(?:\.[0-9]+)+\s+", "", nm)
    nm = re.sub(r"\s*[0-9]+м(ШВВП|Труба.*)$", "", nm).strip()
    if nm.startswith("ерхний "):
        nm = "Шкаф в" + nm
    elif nm.startswith("ижний "):
        nm = "Шкаф н" + nm
    nm = re.sub(r"(?<=[0-9])[xX](?=[0-9])", "х", nm)
    low = nm.lower()
    if "короб 50" in low and u == "м":
        nm = "Короб кабельный 50х50 (хлыст 2 м)"
        q = float(math.ceil(q / 2.0))
        u = "шт."
    elif "лифт пассажирский" in low and u == "кг":
        q, u = 1.0, "шт."
    elif ("д-4 " in low or "д-7.1 " in low) and "57327" in low and u == "л":
        q, u = 1.0, "шт."
    elif "накладка 32" in low and u == "т":
        u = "шт."
    if len(nm) < 3 or q <= 0:
        return False, "", 0.0, u
    return True, nm, q, u
