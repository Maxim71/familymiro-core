# -*- coding: utf-8 -*-
from django.db import models
import uuid
from urllib.parse import quote_plus
from django.contrib.auth.models import User


# 📊 ТОТАЛЬНЫЙ СУБД-РЕЕСТР 76 ГОСТ-НАПРАВЛЕНИЙ ЦОД НПО "СПЛАВ"
OFFICIAL_GOST_NORMS = {
    "01-ГП": "Генеральный план",
    "02-АР0": "Архитектурные решения. Подземная часть",
    "03-АР1.1": "Архитектурные решения. 1 этаж",
    "04-АР1.2": "Архитектурные решения. 2 этаж",
    "05-АР1.3": "Архитектурные решения. 3 этаж",
    "06-АР1.4": "Архитектурные решения. 4 этаж",
    "07-АР1.5": "Архитектурные решения. 5 этаж. Кровля",
    "08-АР2": "Архитектурные решения. Фасады. Разрезы.",
    "09-КЖ0.1": "Котлован",
    "10-КЖ0.2": "Бетонная подготовка и фундаментная плита",
    "11-КЖ0.3": "Вертикальные конструкции -1-го этажа",
    "12-КЖ0.4": "Плита перекрытия -1 этажа",
    "13-КЖ0.5": "Дренаж",
    "14-КЖ1": "Вертикальные конструкции 1-го этажа",
    "15-КЖ2": "Плита перекрытия 1-го этажа",
    "16-КЖ3": "Вертикальные конструкции 2, 3, 4 этажей",
    "17-КЖ4": "Плита перекрытия 2,3,4 этажей",
    "18-КЖ5": "Вертикальные конструкции 5 этажа",
    "19-КЖ6": "Плита покрытия",
    "20-КЖ7": "Конструкции надстроек на кровле и парапеты",
    "21-КЖ8": "Лестницы и промежуточные лестничные площадки",
    "22-КМ1": "Конструкции козырьков и крылец",
    "23-КМ2": "Конструкции ограждений",
    "24-КМ3": "Конструкции металлических лестниц",
    "25-ЭС.0.4кВ": "Электроснабжение (Кл 0.4 кВ)",
    "26-ЭС.6кВ": "Электроснабжение (Кл 6кВ)",
    "27-ЭН": "Наружное освещение",
    "28-ЭМ": "Силовое электрооборудование",
    "29-ЭО": "Электрическое освещение (внутреннее)",
    "30-ИТП.ЭОМ": "Индивидуальный тепловой пункт. Силовое электрооборудование",
    "31-НВ": "Наружное водоснабжение",
    "32-ВК1": "Внутренние системы водоснабжения",
    "33-ВК2": "Внутренние системы канализации",
    "34-НК": "Наружная канализация",
    "35-ДК": "Наружная дождевая канализация",
    "36-ОВ1": "Отопление и теплоснабжение",
    "37-ОВ2": "Общеобменная вентиляция и кондиционирование",
    "38-ПВ": "Противодымная вентиляция",
    "39-ИТП": "Индивидуальный тепловой пункт. Тепломеханика",
    "40-ИТП.УУТЭ": "Индивидуальный тепловой пункт. Узел учета тепловой энергии",
    "41-ТС": "Тепловые сети",
    "42-СКС": "Структурированная кабельная система",
    "43-ССМГН": "Двусторонняя диспетчерская связь с МГН",
    "44-СКК": "Система кабеленесущих конструкций",
    "45-СКС.СБ": "Сеть передачи данных для систем безопасности",
    "46-СС.СКУД": "Система контроля и управления доступом",
    "47-СС.СВДС": "Система видеодомофонной связи",
    "48-СС.СОТС": "Система охранной сигнализации",
    "49-НСС": "Наружные сети связи",
    "50-ОЗДС": "Охранно-защитная дератизационная система",
    "51-СС.СВН": "Система видеонаблюдения",
    "52-СПА": "Автоматическая пожарная сигнализация",
    "53-СОУЭ": "Система оповещения и управления эвакуацией",
    "54-АВТ": "Автоматизация инженерных систем",
    "55-АСУД": "Автоматизированная система управления и диспетчеризации",
    "56-ИТП.АТМ": "Индивидуальный тепловой пункт. Автоматизация",
    "57-ТХ1": "Технологические решения",
    "58-ВТ1": "Вертикальный транспорт. Лифт №1",
    "59-ВТ2": "Вертикальный транспорт. Лифт №2",
    "60-ТС.УУТЭ": "Тепловые сети. Узел учета тепловой энергии",
    "61-ОВ1.ЦОД": "Система вентиляции ЦОД",
    "62-ОВ2.ЦОД": "Система кондиционирования ЦОД",
    "63-АОВ.ЦОД": "Автоматизированная система управления вентиляцией ЦОД",
    "64-ЭОМ.ЦОД": "Силовое электрооборудование и освещение ЦОД",
    "65-СКК.ЦОД": "Система лотков и кабельных каналов ЦОД",
    "66-СКС.ЦОД": "Структурированная кабельная система ЦОД",
    "67-СКУД.ЦОД": "Система контроля и управления доступом ЦОД",
    "68-СОТ.ЦОД": "Система охранного телевидения ЦОД",
    "69-ФП.ЦОД": "Система фальшпола ЦОД",
    "70-АСУД.ЦОД": "Автоматизированная система диспетчеризации ЦОД",
    "71-АУГП.ЦОД": "Система автоматического газового пожаротушения ЦОД",
    "72-СПА.ЦОД": "Система пожарной автоматики ЦОД",
    "73-СРОП.ЦОД": "Система раннего обнаружения пожара ЦОД",
    "74-КЖ0.6": "Конструкции ограждений",
    "75-АР.НВФХМ": "Устройство навесного вентилируемого фасада",
    "76-ЭВКС": "Система защищенной видеоконференцсвязи"
}

class Document(models.Model):
    STAGE_CHOICES = [
        ('WORK', '✅ В производство работ (Штамп ПТО)'),
        ('REVIEW', '⏳ На проверке / Входной контроль'),
        ('ARCHIVED', '🚫 Аннулирован (Заменён новой ревизией)'),
    ]

    title = models.CharField(max_length=255, verbose_name="Наименование комплекта/тома")
    file = models.FileField(upload_to='pdfs/', verbose_name="Файл чертежа (PDF)")
    file_hash = models.CharField("SHA-256 отпечаток", max_length=64, blank=True, db_index=True)
    revision_num = models.PositiveIntegerField("Номер ревизии", default=1)
    work_status = models.CharField(
        "Статус допуска РД", max_length=20, choices=STAGE_CHOICES, default='WORK'
    )
    uploaded_at = models.DateTimeField(auto_now_add=True, verbose_name="Дата загрузки в штаб")
    owner = models.ForeignKey(
    User,
    on_delete=models.CASCADE,
    null=True,
    blank=True,
    verbose_name="Владелец пространства (Компания)"
)

    class Meta:
        verbose_name = "Загруженный чертеж (PDF)"
        verbose_name_plural = "🪐 Склад чертежей Бронепоезда (PDF)"

    def save(self, *args, **kwargs):
        if getattr(self, "client_type", None) == "individual":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = False; self.mod_1c_bitrix = False
        elif getattr(self, "client_type", None) == "ip":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = True; self.mod_1c_bitrix = True
        elif getattr(self, "client_type", None) == "ooo":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = True; self.mod_1c_bitrix = True
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.title} [Рев. {self.revision_num}]"

    @property
    def get_status_icon(self) -> str:
        """Возвращает наглядный строительный штамп допуска для шаблонов."""
        icons = {
            'WORK': '✅ В производство работ',
            'REVIEW': '⏳ На проверке ПТО',
            'ARCHIVED': '🚫 АННУЛИРОВАН (Устарел)',
        }
        return icons.get(self.work_status, '📄 В работе')


class ParsedPage(models.Model):
    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name='pages', verbose_name="Документ")
    page_number = models.IntegerField(db_index=True, verbose_name="Номер страницы")
    text = models.TextField(verbose_name="Распознанный ИИ-текст")
    detected_axes = models.CharField(max_length=100, blank=True, default="", verbose_name="Вырезанные оси")
    detected_k_com = models.CharField(max_length=50, blank=True, default="", verbose_name="Коэффициент уплотнения")

    class Meta:
        ordering = ['document', 'page_number']
        unique_together = ('document', 'page_number')
        verbose_name = "Распознанная страница"
        verbose_name_plural = "📊 Кэш распознанных листов"

    def save(self, *args, **kwargs):
        if getattr(self, "client_type", None) == "individual":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = False; self.mod_1c_bitrix = False
        elif getattr(self, "client_type", None) == "ip":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = True; self.mod_1c_bitrix = True
        elif getattr(self, "client_type", None) == "ooo":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = True; self.mod_1c_bitrix = True
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.document.title} — лист {self.page_number}"

    def get_official_norm_name(self):
        """🧠 ТВОЙ СВЕРХЗРЯЧИЙ МНОГОССЫЛОЧНЫЙ МЕТОД"""
        found = [f"{code} ({desc})"
                 for code, desc in OFFICIAL_GOST_NORMS.items()
                 if code.lower() in self.text.lower()]
        if not found:
            return "Не определено по ГОСТ"
        if len(found) == 1:
            return found[0]
        return f"{found[0]} (+ {len(found) - 1} ссылок: {', '.join(found[1:3])})"

# 🔥 ЖЕЛЕЗОБЕТОННЫЙ ВЗВОД ТАБЛИЦЫ КАДРОВ, КОТОРУЮ ПОТЕРЯЛ ИМПОРТ VIEWS.PY
class ItrStaff(models.Model):

    ITR_ROLES = [
    ('CEO', '👑 Владелец / Директор (CEO)'),
    ('PTO', '📐 Инженер ПТО / Главный архитектор'),
    ('PRORAB', '👷 Начальник участка / Прораб / Мастер СМР'),
    ('SUPPLY', '🛒 Снабженец / Комплектатор (B2B)'),
    ('WAREHOUSE', '📦 Кладовщик / Завскладом'),
    ('ESTIMATOR', '💰 Сметчик / Инженер ОТиЗ'),
    ('SAFETY', '🦺 Инженер ОТ и ТБ (Охрана труда)'),
    ('GEODESY', '🧭 Геодезист / Лаборант стройконтроля'),
]

    staff_id = models.CharField(max_length=50, primary_key=True, verbose_name="Табельный номер")
    name = models.CharField(max_length=150, verbose_name="ФИО сотрудника")
    role_type = models.CharField(max_length=100, verbose_name="Должность")
    rate_per_shift = models.DecimalField(max_digits=10, decimal_places=2, default=0.0, verbose_name="Ставка за смену (руб)")
    owner = models.ForeignKey(
    User,
    on_delete=models.CASCADE,
    null=True,
    blank=True,
    verbose_name="Владелец пространства (Компания)"
)
    class Meta:
        verbose_name = "Инженер ИТР"
        verbose_name_plural = "🪪 Линейный состав ПТО (Кадры)"

    def save(self, *args, **kwargs):
        if getattr(self, "client_type", None) == "individual":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = False; self.mod_1c_bitrix = False
        elif getattr(self, "client_type", None) == "ip":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = True; self.mod_1c_bitrix = True
        elif getattr(self, "client_type", None) == "ooo":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = True; self.mod_1c_bitrix = True
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.name} ({self.role_type})"

class WarehouseTmc(models.Model):
    item_code = models.CharField(max_length=100, primary_key=True, verbose_name="Код материала по ГОСТ")
    nomenclature = models.CharField(max_length=255, verbose_name="Номенклатурное наименование")
    unit = models.CharField(max_length=50, default="ед.", verbose_name="Ед. изм.")

    fact_qty = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    delta_reason = models.CharField(max_length=160, blank=True, default="")
    revision = models.CharField(max_length=32, blank=True, default="v1.0")
    is_approved = models.BooleanField(default=False)

    @property
    def delta_qty(self) -> float:
        if self.fact_qty is None:
            return 0.0
        return round(float(self.fact_qty) - float(self.required_qty or 0), 3)
    stock_balance = models.DecimalField(max_digits=12, decimal_places=2, default=0.0, verbose_name="Остаток на складе")
    owner = models.ForeignKey(
    User,
    on_delete=models.CASCADE,
    null=True,
    blank=True,
    verbose_name="Владелец пространства (Компания)"
)
    class Meta:
        verbose_name = "Материал ТМЦ"
        verbose_name_plural = "🛒 Оперативные остатки ТМЦ (Склад)"

    def save(self, *args, **kwargs):
        if getattr(self, "client_type", None) == "individual":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = False; self.mod_1c_bitrix = False
        elif getattr(self, "client_type", None) == "ip":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = True; self.mod_1c_bitrix = True
        elif getattr(self, "client_type", None) == "ooo":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = True; self.mod_1c_bitrix = True
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.item_code} — {self.nomenclature}"

class TowerCrane(models.Model):
    """🏗️ БАШЕННЫЕ КРАНЫ И МЕХАНИЗАЦИЯ ОБЪЕКТА"""
    code = models.CharField("Инв. номер крана", max_length=30, unique=True)  # Напр. БК-1
    model_name = models.CharField("Марка крана", max_length=100)           # Напр. Liebherr 154 EC-H
    corpus = models.CharField("Зона обслуживания (Корпус)", max_length=50)
    max_load_tons = models.DecimalField("Грузоподъёмность (т)", max_digits=5, decimal_places=2, default=8.0)
    is_active = models.BooleanField("В работе", default=True)

    class Meta:
        verbose_name = "Башенный кран"
        verbose_name_plural = "🏗️ Башенные краны и техника"

    def save(self, *args, **kwargs):
        if getattr(self, "client_type", None) == "individual":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = False; self.mod_1c_bitrix = False
        elif getattr(self, "client_type", None) == "ip":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = True; self.mod_1c_bitrix = True
        elif getattr(self, "client_type", None) == "ooo":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = True; self.mod_1c_bitrix = True
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.code} ({self.model_name}) — {self.corpus}"


class WorkFront(models.Model):
    """🏢 ПАРАЛЛЕЛЬНЫЕ ПОТОКИ РАБОТ (КОРПУС / ЭТАЖ / БРИГАДА)"""
    corpus = models.CharField("Корпус / Секция", max_length=50, default="Корпус 1")
    floor_label = models.CharField("Этаж / Ярус", max_length=30)             # Напр. "1-25 этаж" или "5 этаж"
    axes_range = models.CharField("Диапазон осей", max_length=100)           # Напр. "Оси 1-36 / А-Я"
    brigade_type = models.CharField("Профиль бригады", max_length=100)       # Каменщики, Отделочники, Монолитчики
    work_name = models.CharField("Наименование работ", max_length=255)
    assigned_crane = models.ForeignKey(
    TowerCrane, on_delete=models.SET_NULL, null=True, blank=True, verbose_name="Привязанный кран"
    )
    progress_pct = models.PositiveIntegerField("Готовность (%)", default=0)

    class Meta:
        ordering = ['corpus', 'floor_label', 'brigade_type']
        verbose_name = "Фронт работ (Захватка)"
        verbose_name_plural = "🏢 Фронты работ по этажам и бригадам"

    def save(self, *args, **kwargs):
        if getattr(self, "client_type", None) == "individual":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = False; self.mod_1c_bitrix = False
        elif getattr(self, "client_type", None) == "ip":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = True; self.mod_1c_bitrix = True
        elif getattr(self, "client_type", None) == "ooo":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = True; self.mod_1c_bitrix = True
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.corpus} | {self.floor_label} | {self.brigade_type} — {self.work_name}"

class SectionDict(models.Model):
    code = models.CharField("Шифр", max_length=32, unique=True)
    section = models.CharField("Раздел РД", max_length=100)
    snip_ref = models.CharField("Нормативная ссылка", max_length=120, blank=True)
    snip_url = models.URLField("Ссылка на текст СП/ГОСТ", blank=True)

    class Meta:
        verbose_name = "Шифр раздела (Справочник)"
        verbose_name_plural = "Справочник шифров РД и СП"

    def save(self, *args, **kwargs):
        if getattr(self, "client_type", None) == "individual":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = False; self.mod_1c_bitrix = False
        elif getattr(self, "client_type", None) == "ip":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = True; self.mod_1c_bitrix = True
        elif getattr(self, "client_type", None) == "ooo":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = True; self.mod_1c_bitrix = True
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.code} — {self.section}"

class PurchaseRequest(models.Model):

    fact_qty = models.DecimalField(max_digits=12, decimal_places=3, null=True, blank=True)
    delta_reason = models.CharField(max_length=160, blank=True, default="")
    revision = models.CharField(max_length=32, blank=True, default="v1.0")
    is_approved = models.BooleanField(default=False)

    @property
    def delta_qty(self) -> float:
        if self.fact_qty is None:
            return 0.0
        return round(float(self.fact_qty) - float(self.required_qty or 0), 3)
    RECORD_TYPES = [
        ('BUY', '🛒 Закупка ТМЦ'),
        ('TEP', '📊 ТЭП (График ГПР/ННС)'),
        ('LIMIT', '⚠️ Допуск / Ограничение'),
    ]
    STATUS_CHOICES = [
        ('NEW', '🟡 Новая заявка'),
        ('IN_PROGRESS', '🔵 В закупке / Счёт'),
        ('PAID', '🟢 Оплачено'),
        ('DELIVERED', '✅ На складе / В монтаже'),
    ]

    document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name='purchase_requests')
    record_type = models.CharField("Категория", max_length=10, choices=RECORD_TYPES, default='BUY')
    discipline = models.CharField("Раздел РД", max_length=20, blank=True)
    floor_info = models.CharField("Этаж / Отметка", max_length=60, blank=True)
    room_info = models.CharField("Помещение", max_length=120, blank=True)
    node_cabinet = models.CharField("Шкаф / Узел / Пирог", max_length=120, blank=True)
    material_name = models.CharField("Наименование / Показатель", max_length=255)
    unit = models.CharField("Ед. изм.", max_length=32)
    required_qty = models.DecimalField("По проекту", max_digits=12, decimal_places=2, default=0)
    deficit_qty = models.DecimalField("К закупке", max_digits=12, decimal_places=2, default=0)
    responsible_itr = models.CharField("Ответственный", max_length=120, blank=True)
    status = models.CharField("Статус", max_length=20, choices=STATUS_CHOICES, default='NEW')
    notes = models.CharField("Примечание", max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    brigade_assigned = models.CharField("Бригада / Исполнитель", max_length=120, blank=True)
    progress_pct = models.PositiveSmallIntegerField("Ход выполнения (%)", default=0)
    schedule_hint = models.CharField("График / Срок (смен)", max_length=80, blank=True)


    external_uid = models.UUIDField("API / HTTPS ключ", default=uuid.uuid4, editable=False, db_index=True)
    supplier_url = models.URLField("Ссылка на счёт / поставщика (HTTPS)", max_length=500, blank=True)
    updated_at = models.DateTimeField("Обновлено", auto_now=True)

    @property
    def get_search_url(self) -> str:
        """Генерирует готовую HTTPS-ссылку для мгновенного поиска поставщика и цены."""
        if self.supplier_url:
            return self.supplier_url
        query = quote_plus(f"{self.material_name} купить цена")
        return f"https://yandex.ru{query}"


    class Meta:
        verbose_name = "Позиция спецификации / Заявка"
        verbose_name_plural = "🛒 Заявки, ТЭПы и Допуски ПТО"

    def save(self, *args, **kwargs):
        if getattr(self, "client_type", None) == "individual":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = False; self.mod_1c_bitrix = False
        elif getattr(self, "client_type", None) == "ip":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = True; self.mod_1c_bitrix = True
        elif getattr(self, "client_type", None) == "ooo":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = True; self.mod_1c_bitrix = True
        super().save(*args, **kwargs)

    def __str__(self):
        return f"[{self.get_record_type_display()}] {self.material_name} ({self.deficit_qty} {self.unit})"

class BrigadeSafetyPass(models.Model):
    """Реестр подрядчиков, бригад, допусков ОТ и ТБ и журнал откликов на инструктаж."""
    HAZARD_CHOICES = [
        ('NONE', '🟢 Общестроительные работы (стандартный режим)'),
        ('HEIGHT', '⚠️ ВЫСОТА (> 1.8 м / леса / подмости / кровля)'),
        ('EXCAVATION', '⚠️ КОТЛОВАН / ТРАНШЕЯ (глубина > 1.5 м)'),
        ('ELECTRIC', '⚠️ ЭЛЕКТРОУСТАНОВКИ / ЩИТОВЫЕ (до/свыше 1000В)'),
        ('CRANE', '⚠️ ПОГРУЗОЧНО-РАЗГРУЗОЧНЫЕ / КРАНОВЫЕ РАБОТЫ'),
    ]

    owner = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, verbose_name="Владелец")
    discipline = models.CharField("Раздел РД (КЖ, АР, СКС...)", max_length=32, default="КЖ")
    contractor_name = models.CharField("Подрядчик / Участок", max_length=160, default="Собственные силы (Участок №1)")
    brigadier_name = models.CharField("Бригадир / Ответственный", max_length=120)
    workers_count = models.PositiveSmallIntegerField("Численность бригады (чел.)", default=5)
    contact_channel = models.CharField("Контакт (Telegram ID / Телефон / Email)", max_length=120, blank=True)

    hazard_signal = models.CharField("Сигнал опасности ОТ и ТБ", max_length=20, choices=HAZARD_CHOICES, default='NONE')
    briefing_text = models.TextField("Текст целевого инструктажа", blank=True)

    # Цифровой отклик рабочего/бригадира и утверждение инженером ТБ
    worker_acknowledged = models.BooleanField("Отклик: Инструктаж прочитан и принят", default=False)
    acknowledged_at = models.DateTimeField("Время отклика в журнале ТБ", null=True, blank=True)
    safety_engineer_approved = models.BooleanField("Утверждено инженером ОТ и ТБ", default=False)

    # Фотоотчёт с площадки (СИЗ, ограждения, привязи)
    photo_report = models.ImageField("Фотоотчёт ТБ (СИЗ / Ограждения)", upload_to="safety_photos/%Y/%m/", blank=True, null=True)
    image_url = models.CharField(max_length=500, blank=True, default="")
    updated_at = models.DateTimeField(auto_now=True)

    axes_from_to = models.CharField("Оси / Границы участка (Откуда → Куда)", max_length=120, blank=True)
    elevation_mark = models.CharField("Высотная отметка (Z)", max_length=60, blank=True)
    progress_pct = models.PositiveSmallIntegerField("Выполнение по фотоотчёту (%)", default=0)
    aosr_ready = models.BooleanField("АОСР выпущен (Финансовая броня)", default=False)
    supply_48h_ok = models.BooleanField("Материалы на 48ч обеспечены", default=True)


    class Meta:
        verbose_name = "Допуск бригады и журнал ОТ и ТБ"
        verbose_name_plural = "Реестр бригад и журнал ОТ и ТБ"

    def save(self, *args, **kwargs):
        if getattr(self, "client_type", None) == "individual":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = False; self.mod_1c_bitrix = False
        elif getattr(self, "client_type", None) == "ip":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = True; self.mod_1c_bitrix = True
        elif getattr(self, "client_type", None) == "ooo":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = True; self.mod_1c_bitrix = True
        super().save(*args, **kwargs)

    def __str__(self):
        return f"[{self.discipline}] {self.contractor_name} ({self.workers_count} чел.)"

    @property
    def access_status_badge(self) -> str:
        if self.worker_acknowledged and self.safety_engineer_approved:
            return "🟢 ДОПУСК ОТ И ТБ УТВЕРЖДЁН"
        if self.worker_acknowledged:
            return "🟡 ПРОЧИТАНО (Ждёт утверждения ТБ)"
        return "🔴 НЕТ ОТКЛИКА ПО ИНСТРУКТАЖУ"


class PartnerVendorLead(models.Model):
    """B2B-радар заводов, поставщиков и их прайсов (для вкладки Снабжение и окна Инф())."""
    vendor_name = models.CharField("Поставщик / Завод", max_length=150)
    contact_email = models.EmailField("E-mail поставщика", blank=True)
    website_url = models.URLField("Сайт / Каталог", blank=True)
    category_group = models.CharField("Категория ТМЦ", max_length=100, default="Общестроительные ТМЦ")
    region = models.CharField("Регион поставки", max_length=100, default="г. Тула / ЦФО")
    source_document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="vendor_leads")
    source_page = models.PositiveIntegerField("Лист РД", default=1)
    project_materials = models.TextField("Заложенные позиции и объёмы из РД", blank=True)
    unit_price_rub = models.DecimalField("Ориентир цены (₽ с НДС)", max_digits=12, decimal_places=2, default=0)
    status = models.CharField(
        "Статус B2B",
        max_length=20,
        choices=[
            ("NEW", "Новый лид из РД"),
            ("INVITED", "Запрос счёта отправлен"),
            ("PARTNER", "Аккредитованный партнёр"),
        ],
        default="NEW",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "B2B-поставщик из проекта"
        verbose_name_plural = "B2B-радар поставщиков"
        unique_together = ("vendor_name", "contact_email", "source_document")

    def save(self, *args, **kwargs):
        if getattr(self, "client_type", None) == "individual":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = False; self.mod_1c_bitrix = False
        elif getattr(self, "client_type", None) == "ip":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = True; self.mod_1c_bitrix = True
        elif getattr(self, "client_type", None) == "ooo":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = True; self.mod_1c_bitrix = True
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.vendor_name} ({self.region})"


class BimCrossLink(models.Model):
    """Сквозная инженерная связь узлов, объёмов и коллизий между всеми 76 томами РД, Складом и АОСР."""

    DISCIPLINE_CHOICES = [
        ("GP", "ГП (Генплан и сети)"),
        ("AR", "АР / АИ (Архитектура и отделка)"),
        ("KJ", "КЖ / КМ (Конструктив и фундаменты)"),
        ("ES", "ЭС / ЭОМ (Электроснабжение)"),
        ("OV", "ОВиК / ИТП (Отопление, вентиляция, холод)"),
        ("VK", "ВК / НВК (Водопровод и канализация)"),
        ("SS", "АСУ ТП / СС (Автоматика и связь)"),
        ("WH", "Склад ТМЦ и логистика"),
    ]

    STATUS_CHOICES = [
        ("MATCHED", "✅ Подтверждено в смежном томе и на складе"),
        ("COLLISION", "⚠️ Коллизия / Нет закладной / Расхождение объёмов"),
        ("RFI_SENT", "📨 Отправлен вопрос проектировщику (Авторский надзор)"),
        ("RESOLVED", "🟢 Устранено / Согласовано ПТО"),
        ("INFO", "ℹ️ Справочная привязка по осям"),
    ]

    bim_tag = models.CharField("Сквозной BIM-тег (марка / узел / ввод)", max_length=120, db_index=True)
    axes_and_elevation = models.CharField("Оси, помещение и отметка", max_length=120, blank=True)

    source_discipline = models.CharField("Раздел-источник", max_length=10, choices=DISCIPLINE_CHOICES, default="GP")
    source_document = models.ForeignKey(Document, on_delete=models.CASCADE, related_name="outgoing_bim_links")
    source_page = models.PositiveIntegerField("Лист источника", default=1)
    source_qty = models.DecimalField("Объём в источнике", max_digits=12, decimal_places=2, default=0)

    target_discipline = models.CharField("Смежный раздел / Контур", max_length=10, choices=DISCIPLINE_CHOICES, default="KJ")
    target_document = models.ForeignKey(
        Document, on_delete=models.CASCADE, related_name="incoming_bim_links", null=True, blank=True
    )
    target_page = models.PositiveIntegerField("Связанный лист", null=True, blank=True)
    target_qty = models.DecimalField("Объём в смежном томе", max_digits=12, decimal_places=2, default=0)
    warehouse_qty = models.DecimalField("Остаток на складе ТМЦ", max_digits=12, decimal_places=2, default=0)

    purchase_request = models.ForeignKey(
        "PurchaseRequest", on_delete=models.SET_NULL, null=True, blank=True, related_name="bim_links",
        verbose_name="Связанная заявка на закупку"
    )

    link_status = models.CharField("Статус инженерной сверки", max_length=20, choices=STATUS_CHOICES, default="INFO")
    engineering_note = models.TextField("Инженерный вывод и рекомендации ПТО", blank=True)
    assigned_to = models.CharField("Ответственный (ГИП / ИТР / Снабжение)", max_length=120, default="ПТО Штаб")
    resolved_at = models.DateTimeField("Дата снятия коллизии", null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Сквозная BIM-связь РД"
        verbose_name_plural = "Сквозные BIM-связи РД"
        ordering = ["-created_at"]

    @property
    def qty_delta(self):
        return self.source_qty - self.target_qty

    def save(self, *args, **kwargs):
        if getattr(self, "client_type", None) == "individual":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = False; self.mod_1c_bitrix = False
        elif getattr(self, "client_type", None) == "ip":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = True; self.mod_1c_bitrix = True
        elif getattr(self, "client_type", None) == "ooo":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = True; self.mod_1c_bitrix = True
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.bim_tag} ({self.source_discipline} ↔ {self.target_discipline}) [{self.get_link_status_display()}]"

class PhotoIntake(models.Model):
    """Шлюз приёма фото со стройплощадки («Зрение сокола» + Оси/Высоты + QR/Штрихкоды + Мост 1С)."""
    KIND_CHOICES = [
        ("UPD_INVOICE", "🧾 Накладная / УПД / ТТН (Приход в Склад и 1С)"),
        ("QUALITY_CERT", "📜 Паспорт качества / Сертификат ФЗ-123 (в ИД)"),
        ("TAG_LABEL", "🏷️ Бирка / Этикетка партии / Барабан / QR"),
        ("FIELD_NODE", "📐 Фото узла / Осей / Отметки со стройки"),
    ]
    STATUS_CHOICES = [
        ("VISION_OCR_DONE", "🔵 Распознано («Зрение сокола» + OCR)"),
        ("ACCEPTED_1C", "🟢 Принято на склад / в ИД / готово для 1С"),
    ]

    document = models.ForeignKey(
        Document, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="field_photos", verbose_name="Связанный том РД"
    )
    photo_kind = models.CharField("Тип фотодокумента", max_length=20, choices=KIND_CHOICES, default="UPD_INVOICE")
    image = models.ImageField("Фото со стройки", upload_to="field_photos/%Y/%m/")
    uploaded_by = models.CharField("Кто загрузил", max_length=120, default="ПТО Штаб")

    # Резюме «Зрения сокола» и QR/штрихкодов
    scene_label = models.CharField("Профиль освещения", max_length=80, blank=True, default="")
    sharpness_pct = models.FloatField("Резкость кадра (%)", default=0.0)
    barcode_summary = models.CharField("QR / Штрихкоды", max_length=255, blank=True, default="")

    # Геометрия объекта (Оси и Высоты)
    detected_axes = models.CharField("Оси на фото / в документе", max_length=120, blank=True, default="")
    detected_elevation = models.CharField("Высотная отметка", max_length=60, blank=True, default="")

    # Структурированный пакет для 1С и ИД
    supplier_inn = models.CharField("ИНН поставщика (1С)", max_length=20, blank=True, default="")
    doc_number = models.CharField("№ УПД / Накладной / Паспорта", max_length=120, blank=True, default="")
    ocr_raw_text = models.TextField("Распознанный текст (OCR)", blank=True, default="")
    payload_1c_json = models.JSONField("Готовый пакет реквизитов для 1С", default=dict, blank=True)

    status = models.CharField("Статус", max_length=20, choices=STATUS_CHOICES, default="VISION_OCR_DONE")
    notes = models.CharField("Комментарий / Марка", max_length=255, blank=True, default="")
    created_at = models.DateTimeField("Дата загрузки", auto_now_add=True)

    class Meta:
        verbose_name = "Фотодокумент со стройки"
        verbose_name_plural = "Фотодокументы со стройки (Шлюз 1С / ИД)"
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if getattr(self, "client_type", None) == "individual":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = False; self.mod_1c_bitrix = False
        elif getattr(self, "client_type", None) == "ip":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = True; self.mod_1c_bitrix = True
        elif getattr(self, "client_type", None) == "ooo":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = True; self.mod_1c_bitrix = True
        super().save(*args, **kwargs)

    def __str__(self):
        return f"#{self.id} [{self.get_photo_kind_display()}] {self.doc_number or self.created_at:%d.%m.%Y}"


class StockMovement(models.Model):
    KIND_CHOICES = [
        ("IN_UPD", "\u041f\u0440\u0438\u0445\u043e\u0434 \u043f\u043e \u0423\u041f\u0414 / \u041c-4"),
        ("OUT_M11", "\u0412\u044b\u0434\u0430\u0447\u0430 \u0431\u0440\u0438\u0433\u0430\u0434\u0435 (\u041c-11)"),
        ("OUT_M15_SUB", "\u041f\u0435\u0440\u0435\u0434\u0430\u0447\u0430 \u0441\u0443\u0431\u043f\u043e\u0434\u0440\u044f\u0434\u0447\u0438\u043a\u0443 (\u041c-15)"),
        ("RET_M11", "\u0412\u043e\u0437\u0432\u0440\u0430\u0442 \u043d\u0430 \u0441\u043a\u043b\u0430\u0434 (\u043e\u0441\u0442\u0430\u0442\u043e\u043a)"),
        ("DEFECT_TORG2", "\u0411\u0440\u0430\u043a / \u0432\u043e\u0437\u0432\u0440\u0430\u0442 \u043f\u043e\u0441\u0442\u0430\u0432\u0449\u0438\u043a\u0443 (\u0422\u041e\u0420\u0413-2)"),
        ("WRITE_OFF_AOSR", "\u0421\u043f\u0438\u0441\u0430\u043d\u0438\u0435 \u0432 \u043a\u043e\u043d\u0441\u0442\u0440\u0443\u043a\u0446\u0438\u044e (\u0410\u041e\u0421\u0420 / \u041a\u0421-2)"),
    ]
    DOC_STATUS_CHOICES = [
        ("DRAFT", "\u0427\u0435\u0440\u043d\u043e\u0432\u0438\u043a"),
        ("REVIEW", "\u041d\u0430 \u0441\u043e\u0433\u043b\u0430\u0441\u043e\u0432\u0430\u043d\u0438\u0438"),
        ("CONFIRMED", "\u041f\u043e\u0434\u0442\u0432\u0435\u0440\u0436\u0434\u0451\u043d"),
        ("CANCELLED", "\u041e\u0442\u043c\u0435\u043d\u0451\u043d"),
    ]

    purchase_request = models.ForeignKey(
        PurchaseRequest, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="movements", verbose_name="\u041f\u043e\u0437\u0438\u0446\u0438\u044f \u0413\u041f\u0420 / \u0412\u0435\u0434\u043e\u043c\u043e\u0441\u0442\u0438"
    )
    photo_intake = models.ForeignKey(
        PhotoIntake, on_delete=models.SET_NULL, null=True, blank=True,
        related_name="movements", verbose_name="\u0424\u043e\u0442\u043e \u0423\u041f\u0414 / \u0410\u043a\u0442\u0430"
    )
    movement_kind = models.CharField("\u0412\u0438\u0434 \u0434\u0432\u0438\u0436\u0435\u043d\u0438\u044f", max_length=20, choices=KIND_CHOICES, default="OUT_M11")
    doc_status = models.CharField("\u0421\u0442\u0430\u0442\u0443\u0441 \u0434\u043e\u043a\u0443\u043c\u0435\u043d\u0442\u0430", max_length=20, choices=DOC_STATUS_CHOICES, default="CONFIRMED")
    material_name = models.CharField("\u041d\u0430\u0438\u043c\u0435\u043d\u043e\u0432\u0430\u043d\u0438\u0435 \u0422\u041c\u0426", max_length=255)
    qty = models.FloatField("\u041a\u043e\u043b\u0438\u0447\u0435\u0441\u0442\u0432\u043e", default=0.0)
    unit = models.CharField("\u0415\u0434. \u0438\u0437\u043c.", max_length=32, default="\u0448\u0442.")
    upd_batch_number = models.CharField("\u041f\u0430\u0440\u0442\u0438\u044f / \u2116 \u0423\u041f\u0414", max_length=120, blank=True, default="")
    brigade_or_subcontractor = models.CharField("\u0411\u0440\u0438\u0433\u0430\u0434\u0430 / \u0421\u0443\u0431\u043f\u043e\u0434\u0440\u044f\u0434\u0447\u0438\u043a", max_length=180, blank=True, default="")
    axes_and_ojr = models.CharField("\u041e\u0441\u0438 \u0438 \u0434\u0430\u0442\u0430 \u041e\u0416\u0420", max_length=160, blank=True, default="")
    responsible_itr = models.CharField("\u041e\u0442\u0432\u0435\u0442\u0441\u0442\u0432\u0435\u043d\u043d\u044b\u0439 \u0418\u0422\u0420", max_length=120, default="\u0428\u0442\u0430\u0431 \u041f\u0422\u041e")
    history_log = models.JSONField("\u0418\u0441\u0442\u043e\u0440\u0438\u044f \u0441\u0442\u0430\u0442\u0443\u0441\u043e\u0432", default=list, blank=True)
    created_at = models.DateTimeField("\u0414\u0430\u0442\u0430 \u043e\u043f\u0435\u0440\u0430\u0446\u0438\u0438", auto_now_add=True)

    class Meta:
        verbose_name = "\u0414\u0432\u0438\u0436\u0435\u043d\u0438\u0435 \u0422\u041c\u0426 (\u041c-11 / \u041c-15 / \u0422\u041e\u0420\u0413-2)"
        verbose_name_plural = "\u0414\u0432\u0438\u0436\u0435\u043d\u0438\u0435 \u0422\u041c\u0426 \u0438 \u0410\u043a\u0442\u044b \u043f\u0435\u0440\u0435\u0434\u0430\u0447"
        ordering = ["-created_at"]

    def save(self, *args, **kwargs):
        if getattr(self, "client_type", None) == "individual":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = False; self.mod_1c_bitrix = False
        elif getattr(self, "client_type", None) == "ip":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = True; self.mod_1c_bitrix = True
        elif getattr(self, "client_type", None) == "ooo":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = True; self.mod_1c_bitrix = True
        super().save(*args, **kwargs)

    def __str__(self):
        return f"#{self.id} [{self.get_movement_kind_display()}] {self.material_name} ({self.qty} {self.unit})"


class TechSupervisionRule(models.Model):
    discipline_name = models.CharField(max_length=120)
    keywords = models.CharField(max_length=255)
    legal_basis = models.CharField(max_length=200)
    exec_docs = models.CharField(max_length=255)
    test_protocols = models.CharField(max_length=255)
    journals = models.CharField(max_length=255)
    is_active = models.BooleanField(default=True)
    def save(self, *args, **kwargs):
        if getattr(self, "client_type", None) == "individual":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = False; self.mod_1c_bitrix = False
        elif getattr(self, "client_type", None) == "ip":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = True; self.mod_1c_bitrix = True
        elif getattr(self, "client_type", None) == "ooo":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = True; self.mod_1c_bitrix = True
        super().save(*args, **kwargs)

    def __str__(self):
        return self.discipline_name


class MaterialPriceCatalog(models.Model):
    keyword = models.CharField(max_length=120, unique=True)
    canonical_name = models.CharField(max_length=255)
    base_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    analog_name = models.CharField(max_length=255, blank=True, default="")
    analog_price = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    supplier = models.CharField(max_length=160, default="ЭТМ Тула / Русский Свет")
    updated_at = models.DateTimeField(auto_now=True)
    def save(self, *args, **kwargs):
        if getattr(self, "client_type", None) == "individual":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = False; self.mod_1c_bitrix = False
        elif getattr(self, "client_type", None) == "ip":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = True; self.mod_1c_bitrix = True
        elif getattr(self, "client_type", None) == "ooo":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = True; self.mod_1c_bitrix = True
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.canonical_name} ({self.base_price} ₽)"


class KeyAliasRegistry(models.Model):
    scope = models.CharField(max_length=40, default="api")
    canonical_key = models.CharField(max_length=120)
    alias_key = models.CharField(max_length=120)
    is_active = models.BooleanField(default=True)
    updated_at = models.DateTimeField(auto_now=True)
    class Meta:
        unique_together = ("scope", "canonical_key", "alias_key")
    def save(self, *args, **kwargs):
        if getattr(self, "client_type", None) == "individual":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = False; self.mod_1c_bitrix = False
        elif getattr(self, "client_type", None) == "ip":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = True; self.mod_1c_bitrix = True
        elif getattr(self, "client_type", None) == "ooo":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = True; self.mod_1c_bitrix = True
        super().save(*args, **kwargs)

    def __str__(self):
        return f"[{self.scope}] {self.canonical_key} <-> {self.alias_key}"

class KeyChangeAuditLog(models.Model):
    action = models.CharField(max_length=32)
    scope = models.CharField(max_length=40, default="api")
    canonical_key = models.CharField(max_length=120)
    old_alias = models.CharField(max_length=120, blank=True, default="")
    new_alias = models.CharField(max_length=120, blank=True, default="")
    created_at = models.DateTimeField(auto_now_add=True)
    def save(self, *args, **kwargs):
        if getattr(self, "client_type", None) == "individual":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = False; self.mod_1c_bitrix = False
        elif getattr(self, "client_type", None) == "ip":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = True; self.mod_1c_bitrix = True
        elif getattr(self, "client_type", None) == "ooo":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = True; self.mod_1c_bitrix = True
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.created_at:%Y-%m-%d %H:%M:%S} | {self.action} | {self.canonical_key}: {self.old_alias} -> {self.new_alias}"


class JsonLdConfig(models.Model):
    base_domain = models.URLField("\u041e\u0431\u044a\u0451\u043c?? \u041e\u0431\u044a\u0451\u043c JSON-LD", default="https://familymiro.ru")
    namespace_path = models.CharField("\u0423\u0437\u0435\u043b \u041e\u0431\u044a\u0451\u043c??", max_length=120, default="/ns/construction#")

    class Meta:
        verbose_name = "\u041a\u043e\u043d\u0444\u0438\u0433\u0443\u0440\u0430\u0446\u0438\u044f \u0441\u0442\u0430\u043d\u0434\u0430\u0440\u0442\u0430 JSON-LD"
        verbose_name_plural = "\u041a\u043e\u043d\u0444\u0438\u0433\u0443\u0440\u0430\u0446\u0438\u044f \u0441\u0442\u0430\u043d\u0434\u0430\u0440\u0442\u0430 JSON-LD"

    def save(self, *args, **kwargs):
        if getattr(self, "client_type", None) == "individual":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = False; self.mod_1c_bitrix = False
        elif getattr(self, "client_type", None) == "ip":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = True; self.mod_1c_bitrix = True
        elif getattr(self, "client_type", None) == "ooo":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = True; self.mod_1c_bitrix = True
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.base_domain.rstrip('/')}{self.namespace_path}"

    @classmethod
    def get_ns(cls) -> str:
        obj = cls.objects.order_by("id").first()
        if not obj:
            return "https://familymiro.ru"
        return f"{obj.base_domain.rstrip('/')}/{obj.namespace_path.lstrip('/')}"


class PortalComposerProfile(models.Model):
    customer_name = models.CharField("\u0417\u0430\u043a\u0430\u0437\u0447\u0438\u043a / \u041f\u0440\u043e\u0435\u043a\u0442", max_length=160, default="\u041e\u0441\u043d\u043e\u0432\u043d\u043e\u0439 \u043f\u043e\u0440\u0442\u0430\u043b FamilyMiro")
    CLIENT_CHOICES = [
        ("individual", "\u0424\u0438\u0437\u043b\u0438\u0446\u043e (\u0427\u0430\u0441\u0442\u043d\u044b\u0439 \u0434\u043e\u043c / \u041e\u0442\u0434\u0435\u043b\u043a\u0430)"),
        ("ip", "\u0418\u041f (\u0423\u0421\u041d / \u041f\u0430\u0442\u0435\u043d\u0442)"),
        ("ooo", "\u041e\u041e\u041e (\u0413\u0435\u043d\u043f\u043e\u0434\u0440\u044f\u0434 / \u0426\u041e\u0414 / \u041d\u0414\u0421)"),
    ]
    client_type = models.CharField("\u0422\u0438\u043f \u0437\u0430\u043a\u0430\u0437\u0447\u0438\u043a\u0430 (\u0410\u0432\u0442\u043e-\u0441\u0431\u043e\u0440)", max_length=20, choices=CLIENT_CHOICES, default="individual")
    domain_or_ip = models.CharField("IP \u0438\u043b\u0438 \u0414\u043e\u043c\u0435\u043d", max_length=200, default="192.168.201.163:8080")
    bot_username = models.CharField("Telegram-\u0431\u043e\u0442 \u0437\u0430\u043a\u0430\u0437\u0447\u0438\u043a\u0430", max_length=100, blank=True, default="@MiroFamilySecurityBot")
    mod_parser = models.BooleanField("\u041c\u043e\u0434\u0443\u043b\u044c 1: \u041f\u0430\u0440\u0441\u0435\u0440 PDF / DXF / \u0421\u043e\u043a\u043e\u043b", default=False)
    mod_warehouse = models.BooleanField("\u041c\u043e\u0434\u0443\u043b\u044c 2: \u0421\u043a\u043b\u0430\u0434 \u0438 \u0425\u043e\u043b\u043e\u0434\u043d\u044b\u0439 \u0432\u0437\u043e\u0440", default=False)
    mod_commercial = models.BooleanField("\u041c\u043e\u0434\u0443\u043b\u044c 3: \u041a\u043e\u043d\u044a\u044e\u043d\u043a\u0442\u0443\u0440\u0430 3 \u0434\u0438\u043b\u0435\u0440\u043e\u0432 \u0438 \u041a\u041f", default=False)
    mod_journals_aosr = models.BooleanField("\u041c\u043e\u0434\u0443\u043b\u044c 4: \u0410\u0432\u0442\u043e-\u0416\u0443\u0440\u043d\u0430\u043b\u044b \u0438 \u0410\u041e\u0421\u0420 344/\u043f\u0440", default=False)
    mod_1c_bitrix = models.BooleanField("\u041c\u043e\u0434\u0443\u043b\u044c 5: \u0428\u043b\u044e\u0437 1\u0421 XML / \u0411\u0438\u0442\u0440\u0438\u043a\u044124 JSON", default=False)
    is_active = models.BooleanField("\u0410\u043a\u0442\u0438\u0432\u043d\u044b\u0439 \u043f\u0440\u043e\u0444\u0438\u043b\u044c", default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "\u041a\u043e\u043d\u0441\u0442\u0440\u0443\u043a\u0442\u043e\u0440 IP / \u0414\u043e\u043c\u0435\u043d\u0430 \u0438 \u0414\u0435\u043a\u043e\u043c\u043f\u043e\u0437\u0438\u0446\u0438\u0438"
        verbose_name_plural = "\u041a\u043e\u043d\u0441\u0442\u0440\u0443\u043a\u0442\u043e\u0440 IP / \u0414\u043e\u043c\u0435\u043d\u0430 \u0438 \u0414\u0435\u043a\u043e\u043c\u043f\u043e\u0437\u0438\u0446\u0438\u0438"

    def save(self, *args, **kwargs):
        if getattr(self, "client_type", None) == "individual":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = False; self.mod_1c_bitrix = False
        elif getattr(self, "client_type", None) == "ip":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = True; self.mod_1c_bitrix = True
        elif getattr(self, "client_type", None) == "ooo":
            self.mod_parser = True; self.mod_warehouse = True; self.mod_commercial = True; self.mod_journals_aosr = True; self.mod_1c_bitrix = True
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.customer_name} ({self.domain_or_ip})"
from storage_control.ops_models import EdoEnvelope, NodePhotoRecord, ObjectStageEvent, OcrJob  # noqa: F401
