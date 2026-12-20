# -*- coding: utf-8 -*-
import os
import re
import openpyxl
from pypdf import PdfReader
from openpyxl.utils import get_column_letter
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

def parse_local_blueprint():
    # Наш точный физический путь к чертежу ГП на твоем жестком диске
    pdf_path = r"C:\Users\PC\3D Objects\rarmypars\01-ГП (Генеральный план)\01-24.0454-Р-ГП.pdf"
    out_excel = "Vedomost_Listov_GP.xlsx"
    
    print(f"🪐 [LOCALHOST CORE]: Начинаем раскопку чертежа ГП: {pdf_path}")
    
    if not os.path.exists(pdf_path):
        print("🚨 КРИТИЧЕСКАЯ ОШИБКА: Файл чертежа ГП отсутствует по указанному пути!")
        return

    # Создаем чистый Excel-отчет под три колонки
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Ведомость листов ГП"
    ws.sheet_view.showGridLines = True
    
    # Жестко фиксируем заголовки по ГОСТ 21.1101-2013
    ws.append(["Лист", "Наименование", "Примечание"])
    
    fh = Font(name="Arial", size=10, bold=True, color="FFFFFF")
    fill_h = PatternFill(start_color="1F497D", end_color="1F497D", fill_type="solid")
    tb = Border(left=Side(style="thin", color="D9D9D9"), right=Side(style="thin", color="D9D9D9"), top=Side(style="thin", color="D9D9D9"), bottom=Side(style="thin", color="D9D9D9"))
    
    for c in range(1, 4):
        cell = ws.cell(row=1, column=c)
        cell.font = fh; cell.fill = fill_h; cell.alignment = Alignment(horizontal="center", vertical="center")

    extracted_sheets = []
    try:
        reader = PdfReader(pdf_path)
        full_text = ""
        for page in reader.pages:
            t = page.extract_text()
            if t: full_text += t + "\n"
            
        # Нащупываем ключевой ГОСТ-маркер начала таблицы чертежей основного комплекта
        start_marker = "Ведомость рабочих чертежей основного комплекта"
        if start_marker.lower() in full_text.lower():
            table_part = full_text.split(start_marker, 1)[-1]
            lines = [l.strip() for l in table_part.split("\n") if l.strip()]
            
            sheet_counter = 1
            for line in lines:
                if any(x in line.lower() for x in ["наименование", "примечание", "формат", "лист", "стадия", "нпо сплав", "24.0454"]):
                    continue
                if len(line) > 5:
                    extracted_sheets.append([str(sheet_counter), line, ""])
                    sheet_counter += 1
        
        # Если маркерная шапка не вернула строк, делаем фолбэк-сканирование по ключевым узлам ГП
        if not extracted_sheets:
            fallback_keywords = ["Общие данные", "Разбивочный план", "План организации рельефа", "План земляных масс", "План благоустройства", "Сводный план сетей"]
            lines = [l.strip() for l in full_text.split("\n") if l.strip()]
            sheet_counter = 1
            for line in lines:
                if any(kw.lower() in line.lower() for kw in fallback_keywords) and len(line) < 100:
                    cleaned_name = re.sub(r'^\d+\s+', '', line).strip()
                    if cleaned_name and [str(sheet_counter), cleaned_name, ""] not in extracted_sheets:
                        extracted_sheets.append([str(sheet_counter), cleaned_name, ""])
                        sheet_counter += 1

        # Выгружаем отфильтрованные и пронумерованные строки в Excel
        for row_data in extracted_sheets:
            ws.append(row_data)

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
        print(f"🟢 [SUCCESS]: Конвейер отработал! Извлечено {len(extracted_sheets)} листов основного комплекта.")
        print(f"📊 Сформированная таблица листов ГП успешно сохранена: {os.path.abspath(out_excel)}")
        print("💰 Решение готово! Можно отправлять заказчику и собирать кэш!")
        
    except Exception as e:
        print(f"🚨 КРАШ ПАРСЕРА: {str(e)}")

if __name__ == "__main__":
    parse_local_blueprint()
