# -*- coding: utf-8 -*-
import os
import re
import openpyxl
from pypdf import PdfReader
from openpyxl.utils import get_column_letter

def run_parser():
    # Физический ИТР-путь к бинарной ведомости на твоем жестком диске
    pdf_path = r"C:\Users\PC\3D Objects\rarmypars\00-Ведомость комплектов рабочих чертежей\24.0454-Р-Ведомость томов РД.pdf"
    out_excel = "Spisok_Tomov_RD.xlsx"
    
    print(f"🪐 [FREELANCE CORE]: Загрузка бинарной матрицы PDF: {pdf_path}")
    
    if not os.path.exists(pdf_path):
        print("🚨 КРИТИЧЕСКАЯ ОШИБКА: Файл ведомости отсутствует по указанному пути!")
        return

    # Создаем чистый Excel бланк для сдачи заказчику
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Ведомость томов РД"
    ws.sheet_view.showGridLines = True
    
    # Шапка таблицы по ГОСТу
    ws.append(["Шифр / Код раздела (А)", "Наименование комплекта рабочих чертежей (B)", "Статья (C)"])
    
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    fh = Font(name="Arial", size=10, bold=True, color="FFFFFF")
    fill_h = PatternFill(start_color="1F497D", end_color="1F497D", fill_type="solid")
    tb = Border(left=Side(style="thin", color="D9D9D9"), right=Side(style="thin", color="D9D9D9"), top=Side(style="thin", color="D9D9D9"), bottom=Side(style="thin", color="D9D9D9"))
    
    for c in range(1, 4):
        cell = ws.cell(row=1, column=c)
        cell.font = fh
        cell.fill = fill_h
        cell.alignment = Alignment(horizontal="center", vertical="center")

    count = 0
    try:
        reader = PdfReader(pdf_path)
        print(f"⏳ Всего страниц обнаружено в PDF-документе: {len(reader.pages)}")
        
        for page in reader.pages:
            txt = page.extract_text()
            if not txt: 
                continue
                
            for line in txt.split("\n"):
                ls = line.strip()
                
                # Игнорируем строки штампов, номеров страниц и колонтитулов
                if any(x in ls.lower() for x in ["формат", "лист", "страница", "ведомость томов", "наименование"]):
                    continue
                
                # Всеядная регулярка под стадии Р, П, R, P и этажи
                match = re.search(r'([\w\d\.]+-[РПRP]-[A-ЯD\d\.]+)\s+(.*)', ls)
                if match:
                    section_id = match.group(1).strip()
                    section_name = match.group(2).strip()
                    
                    # Убираем цепочки точек, сохраняя цифры
                    section_name = re.sub(r'[\.\s_]{3,}', '', section_name)
                    if len(section_name) > 3:
                        ws.append([section_id, section_name, "РД"])
                        count += 1
                else:
                    # Регулярка под стандартные ПТО коды ГОСТ
                    match_simple = re.search(r'^(\d{2}-[А-ЯA-Z\d\.]+)\s+(.*)', ls)
                    if match_simple:
                        section_id = match_simple.group(1).strip()
                        section_name = match_simple.group(2).strip()
                        section_name = re.sub(r'[\.\s_]{3,}', '', section_name)
                        if len(section_name) > 3:
                            ws.append([section_id, section_name, "РД"])
                            count += 1
                        
        # 🔥 ИСПРАВЛЕНО НАВЕК: Извлекаем индекс колонки из первой ячейки кортежа col[0].column
        for col in ws.columns:
            if len(col) > 0:
                max_len = max(len(str(cell.value or "")) for cell in col)
                col_letter = get_column_letter(col[0].column)
                ws.column_dimensions[col_letter].width = max(max_len + 4, 15)
            
            for cell in col:
                if cell.row > 1: 
                    cell.border = tb
                    if cell.column in (1, 3): 
                        cell.alignment = Alignment(horizontal="center", vertical="center")
                    else:
                        cell.alignment = Alignment(horizontal="left", vertical="center")

        wb.save(out_excel)
        print(f"🟢 [FREELANCE SUCCESS]: Экстракция выполнена! Извлечено {count} чистых ИТР-сущностей.")
        print(f"📊 Сводная таблица успешно сохранена: {os.path.abspath(out_excel)}")
        print("💰 Работа полностью сдана! Можно забирать 500 рублей!")
        
    except Exception as e:
        print(f"🚨 КРАШ ДВИЖКА ПАРСЕРА: {str(e)}")

if __name__ == "__main__":
    run_parser()
