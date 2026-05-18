import sqlite3

db_path = r'c:\Users\MANWAH\Documents\trae_projects\LawyerSystem\backend\legal_ledger.db'
conn = sqlite3.connect(db_path)
cur = conn.cursor()

cur.execute("PRAGMA table_info(cases)")
cols = [c[1] for c in cur.fetchall()]

if 'handlers' not in cols:
    cur.execute("ALTER TABLE cases ADD COLUMN handlers TEXT")
    print('Added handlers column')
else:
    print('handlers column already exists')

conn.commit()
cur.execute("PRAGMA table_info(cases)")
cols = [c[1] for c in cur.fetchall()]
print(f'handlers in columns: {"handlers" in cols}')
conn.close()
print('Done!')
