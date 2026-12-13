# -*- coding: utf-8 -*-
import os
import django
import openpyxl

# В взведенном изолированном окружении подгружаем настройки Django холдинга
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')
django.setup()

from storage_control.models import ConstructionSection

def import_excel_to_sqlite():
    excel_path = "Spisok_Tomov_RD.xlsx"
    print(f"🪐 [ITR-MIGRATOR]: Читаем файл ведомости: {excel_path}...")
    
    if not os.path.exists(excel_path):
        print("🚨 ОШИБКА: Файл Spisok_Tomov_RD.xlsx не найден в корне папки app!")
        return

    wb = openpyxl.load_workbook(excel_path)
    ws = wb.active
    
    count = 0
    # Пропускаем первую строку (шапку таблицы) и идем по всем 69 ИТР-строкам
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row[0] or not row[1]:
            continue
            
        s_id = str(row[0]).strip()
        s_name = str(row[1]).strip()
        
        # Записываем или обновляем марку в СУБД SQLite песочницы
        section, created = ConstructionSection.objects.get_or_create(
            section_id=s_id,
            defaults={'name': s_name}
        )
        if created:
            count += 1

    print(f"🟢 [ИТР-ВЗВОД УСПЕШНО ЗАВЕРШЕН]: В СУБД залито {count} новых марок РД!")
    print("🚀 Справочник полностью укомплектован под новые требования объекта!")

if __name__ == "__main__":
    import_excel_to_sqlite()
