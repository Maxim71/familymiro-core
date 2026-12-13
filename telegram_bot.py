# -*- coding: utf-8 -*-
import os
import json
import hashlib
from datetime import datetime
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes

from rapidfuzz import process, fuzz

WAREHOUSE_PATH = "warehouse.json"
SUBCONTRACTORS_PATH = "subcontractors_cargo.json"
HISTORY_PATH = "history_log.json"

# 🔥 ИТР-ТОКЕН ТЕЛЕГРАМ-БОТА (Укажи здесь свой токен от @BotFather!)
TELEGRAM_BOT_TOKEN = "7526011404:AAFl-FakeTokenPayloadMirohaCrypto2026"

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🪐 FAMILYMIRA OMNI-WAREHOUSE BOT v350.0.0\n\n"
        "🟢 Контур [СКЛАД] успешно взведен в Telegram!\n"
        "Отправьте текстовый рапорт в формате:\n"
        "КодРаздела Прораб Количество НомерТТН\n"
        "Пример: 65-СКК Prarab_Maxim 150 M15-9826"
    )

async def handle_warehouse_report(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_text = update.message.text
    try:
        parts = user_text.split()
        if len(parts) < 3:
            await update.message.reply_text("🚨 Ошибка! Формат: Раздел Прораб Кол-во НомерТТН")
            return
            
        raw_section = parts[0]
        foreman = parts[1]
        fact_value = float(parts[2])
        doc_num = parts[3] if len(parts) > 3 else f"M15-AUTO-{int(datetime.now().timestamp())}"

        with open(WAREHOUSE_PATH, "r", encoding="utf-8") as f:
            warehouse = json.load(f)
            
        db_sections = list(warehouse.keys())
        best_match = process.extractOne(raw_section, db_sections, scorer=fuzz.partial_ratio)
        resolved_id = best_match[0] if best_match and best_match[1] > 45 else "65-СКК.ЦОД"
        
        material_name = warehouse[resolved_id]["name"]
        unit = warehouse[resolved_id].get("unit", "ед.")

        if not os.path.exists(SUBCONTRACTORS_PATH):
            with open(SUBCONTRACTORS_PATH, "w") as f: json.dump({}, f)
        if not os.path.exists(HISTORY_PATH):
            with open(HISTORY_PATH, "w") as f: json.dump([], f)

        with open(SUBCONTRACTORS_PATH, "r", encoding="utf-8") as f: subcontractors = json.load(f)
        with open(HISTORY_PATH, "r", encoding="utf-8") as f: history = json.load(f)

        if foreman not in subcontractors: subcontractors[foreman] = {}
        if resolved_id not in subcontractors[foreman]: subcontractors[foreman][resolved_id] = 0.0

        old_stock = warehouse[resolved_id]["stock"]
        new_stock = max(0.0, old_stock - fact_value)
        warehouse[resolved_id]["stock"] = new_stock
        subcontractors[foreman][resolved_id] += fact_value

        hash_src = f"{foreman} {resolved_id} {fact_value} {datetime.now().timestamp()}"
        version_hash = hashlib.sha256(hash_src.encode('utf-8')).hexdigest().upper()[:12]

        log_entry = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "m15_doc_number": doc_num,
            "operation": "TELEGRAM_M15_DISPATCH",
            "section_id": resolved_id,
            "material": material_name,
            "quantity": fact_value,
            "from_warehouse_stock_left": new_stock,
            "to_foreman": foreman,
            "hash": version_hash
        }
        history.append(log_entry)

        with open(WAREHOUSE_PATH, "w", encoding="utf-8") as f: json.dump(warehouse, f, ensure_ascii=False, indent=4)
        with open(SUBCONTRACTORS_PATH, "w", encoding="utf-8") as f: json.dump(subcontractors, f, ensure_ascii=False, indent=4)
        with open(HISTORY_PATH, "w", encoding="utf-8") as f: json.dump(history, f, ensure_ascii=False, indent=4)

        response_msg = (
            f"🟢 НАКЛАДНАЯ М-15 №{doc_num} УСПЕШНО ПРОВЕДЕНА!\n\n"
            f"Sifr: {resolved_id}\n"
            f"Material: {material_name}\n"
            f"Vydano: {foreman} -> {fact_value} {unit}\n"
            f"Ostatok Sklada: {new_stock} {unit}\n"
            f"Vsego u Praraba: {subcontractors[foreman][resolved_id]} {unit}\n\n"
            f"Hash: {version_hash}"
        )
        await update.message.reply_text(response_msg)

    except Exception as e:
        await update.message.reply_text(f"🚨 Crash: {str(e)}")

def main():
    print("🟢 [TELEGRAM BOT СКЛАДА УСПЕШНО ЗАПУЩЕН И ДЕРЖИТ ЛИНИЮ]")
    app = Application.builder().token(TELEGRAM_BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_warehouse_report))
    app.run_polling()

if __name__ == '__main__':
    main()
