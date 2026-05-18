import sqlite3

db_path = r'c:\Users\MANWAH\Documents\trae_projects\LawyerSystem\backend\legal_ledger.db'
conn = sqlite3.connect(db_path)
cur = conn.cursor()

cur.execute("PRAGMA table_info(court_reminders)")
cols = [c[1] for c in cur.fetchall()]

if 'case_id' not in cols:
    cur.execute("ALTER TABLE court_reminders ADD COLUMN case_id INTEGER")
    print('Added case_id column')

if 'hearing_status' not in cols:
    cur.execute("ALTER TABLE court_reminders ADD COLUMN hearing_status TEXT")
    print('Added hearing_status column')

conn.commit()
cur.execute("PRAGMA table_info(court_reminders)")
cols = [c[1] for c in cur.fetchall()]
print(f'Final columns: {cols}')
conn.close()
print('Done!')
