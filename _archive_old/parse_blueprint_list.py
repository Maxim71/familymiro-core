# -*- coding: utf-8 -*-
import os
import sys
import django

# 🪐 1. ИНИЦИАЛИЗАЦИЯ ДЕКЛАРАЦИИ ОКРУЖЕНИЯ DJANGO
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "core.settings")
django.setup()

from storage_control.models import ConstructionSection

def parse_and_seed_blueprint():
    # 🔥 УКАЖИ ТОЧНЫЙ ПУТЬ К ТВОЕМУ ФАЙЛУ ВЕДОМОСТИ
    file_path = r"C:\Users\PC\3D Objects\rarmypars\00-Ведомость комплектов рабочих чертежей.txt"
    
    print(f"🪐 [FREELANCE PARSER]: Начинаем сквозной анализ файла {file_path}...")
    
    if not os.path.exists(file_path):
        # Фолбэк на случай, если файл лежит прямо в папке app
        file_path = "00-Ведомость комплектов рабочих чертежей.txt"
        if not os.path.exists(file_path):
            print("🚨 ОШИБКА: Файл ведомости не найден! Проверь путь к файлу.")
            return

    # Автоопределение кодировки Windows (CP1251) или UTF-8
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
        logger_encoding = "UTF-8"
    except UnicodeDecodeError:
        with open(file_path, "r", encoding="windows-1251") as f:
            lines = f.readlines()
        logger_encoding = "CP1251 (Windows-ANSI)"

    print(f"📊 Обнаружена кодировка файла: {logger_encoding} | Всего строк: {len(lines)}")
    print("-" * 60)

    success_count = 0
    skipped_count = 0

    # 🪐 2. ЦИКЛ ОБРАБОТКИ СТРОК ВЕДОМОСТИ
    for line in lines:
        cleaned_line = line.strip()
        if not cleaned_line or cleaned_line.startswith("#") or "Ведомость" in cleaned_line:
            continue  # Пропускаем пустые строки, комментарии и заголовки шапки

        # Пытаемся расколоть строку по самым популярным строительным разделителям:
        # Табуляция (\t), двоеточие, точка с запятой или длинное тире
        parts = []
        for delimiter in ["\t", ";", " — ", " - ", "   "]:
            if delimiter in cleaned_line:
                parts = cleaned_line.split(delimiter, 1)
                break

        # Если стандартные разделители не сработали — колем по первому пробелу
        if not parts and " " in cleaned_line:
            parts = cleaned_line.split(" ", 1)

        if len(parts) == 2:
            section_id = parts[0].strip().replace('"', '').replace("'", "")
            section_name = parts[1].strip().replace('"', '').replace("'", "")
            
            # Страхуем длину шифра, чтобы не переполнить max_length=20 в СУБД
            if len(section_id) > 20:
                section_id = section_id[:20]

            # Намертво заземляем запись в СУБД SQLite через метод update_or_create
            # Если такой раздел уже есть — обновим название, если нет — создадим с нуля!
            obj, created = ConstructionSection.objects.update_or_create(
                section_id=section_id,
                defaults={"name": section_name}
            )
            
            status_text = "СОЗДАН" if created else "ОБНОВЛЕН"
            print(f"  🟢 [{status_text}] Раздел: {section_id} -> {section_name}")
            success_count += 1
        else:
            print(f"  ⚠️  [ПРОПУСК СТРОКИ (Неверный формат)]: {cleaned_line}")
            skipped_count += 1

    print("-" * 60)
    print(f"🚀 ИТР-ПАРСИНГ ЗАВЕРШЕН ПОД КЛЮЧ!")
    print(f"📊 Успешно залито в СУБД SQLite: {success_count} марок ГОСТ")
    print(f"📊 Пропущено неформатных строк: {skipped_count}")

if __name__ == "__main__":
    parse_and_seed_blueprint()
