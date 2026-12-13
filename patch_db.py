# -*- coding: utf-8 -*-
import sqlite3
from datetime import datetime

def run_patch():
    db = "sandbox.db"
    print(f"🪐 [SQL-CORE]: Connecting to database: {db}")
    
    conn = sqlite3.connect(db)
    cur = conn.cursor()
    cur.execute("PRAGMA foreign_keys = ON;")

    # 🚀 СЖАТЫЙ МОНОЛИТ ТАБЛИЦЫ КАДРОВ И ВЕРСИЙ ПЛАНИРОВАНИЯ
    cur.execute('''
        CREATE TABLE IF NOT EXISTS itr_staff (
            id TEXT PRIMARY KEY,
            name TEXT NOT NULL,
            role_type TEXT,
            specialization TEXT,
            assigned_section_id TEXT,
            rate_per_shift REAL DEFAULT 0.0,
            employment_status TEXT DEFAULT 'Free',
            updated_at TEXT,
            version INTEGER DEFAULT 1
        )
    ''')

    # АВТОВЗВОД ТРАНЗАКЦИИ: Инжектируем ИТР-метрики и обновляем цикл
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    cur.execute('''
        INSERT OR REPLACE INTO itr_staff (
            id, name, role_type, specialization, assigned_section_id, 
            rate_per_shift, employment_status, updated_at, version
        ) VALUES (
            'ITR-MAX-77', 'Foreman_Maxim', 'Foreman', 'Structural_Works', 
            '24.0454-R-KZH', 6500.0, 'Active', ?, 1
        )
    ''', (now,))
    
    conn.commit()
    conn.close()
    print("🟢 [SUCCESS]: Micro-core SQL structure is fully deployed!")

if __name__ == "__main__":
    run_patch()
