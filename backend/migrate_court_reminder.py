import sqlite3

db_path = r'c:\Users\MANWAH\Documents\trae_projects\LawyerSystem\backend\legal_ledger.db'
conn = sqlite3.connect(db_path)
cur = conn.cursor()

cur.execute("""
CREATE TABLE IF NOT EXISTS court_reminders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    court_date DATE NOT NULL,
    court_name TEXT,
    handler_id INTEGER NOT NULL,
    court_time TEXT,
    subject_amount REAL DEFAULT 0,
    case_name TEXT,
    plaintiff TEXT,
    defendant TEXT,
    is_active BOOLEAN DEFAULT 1,
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (handler_id) REFERENCES users(id)
)
""")

conn.commit()

cur.execute("PRAGMA table_info(court_reminders)")
cols = cur.fetchall()
print('court_reminders table columns:')
for c in cols:
    print(f'  {c}')

conn.close()
print('Done!')
