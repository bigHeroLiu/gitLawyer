import sqlite3

db_path = r'c:\Users\MANWAH\Documents\trae_projects\LawyerSystem\backend\legal_ledger.db'
conn = sqlite3.connect(db_path)
cur = conn.cursor()

# Get all tables
cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [r[0] for r in cur.fetchall()]
print('All tables:', tables)

# Delete data in correct order (respecting foreign keys)
cur.execute("SELECT count(*) FROM cases")
print(f'Cases before: {cur.fetchone()[0]}')
cur.execute("DELETE FROM cases")
print(f'Cases deleted: {cur.rowcount}')

cur.execute("SELECT count(*) FROM documents")
print(f'Documents before: {cur.fetchone()[0]}')
cur.execute("DELETE FROM documents")
print(f'Documents deleted: {cur.rowcount}')

cur.execute("SELECT count(*) FROM case_progress")
print(f'CaseProgress before: {cur.fetchone()[0]}')
cur.execute("DELETE FROM case_progress")
print(f'CaseProgress deleted: {cur.rowcount}')

cur.execute("SELECT count(*) FROM notifications")
print(f'Notifications before: {cur.fetchone()[0]}')
cur.execute("DELETE FROM notifications")
print(f'Notifications deleted: {cur.rowcount}')

cur.execute("SELECT count(*) FROM reminders")
print(f'Reminders before: {cur.fetchone()[0]}')
cur.execute("DELETE FROM reminders")
print(f'Reminders deleted: {cur.rowcount}')

conn.commit()

# Reset autoincrement if sqlite_sequence exists
cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='sqlite_sequence'")
if cur.fetchone():
    for table in ['cases', 'documents', 'case_progress', 'notifications', 'reminders']:
        cur.execute(f"DELETE FROM sqlite_sequence WHERE name='{table}'")
    print('\nReset autoincrement sequences')
else:
    print('\nNo sqlite_sequence table (autoincrement not used)')

conn.commit()

# Verify
for t in ['cases', 'documents', 'case_progress', 'notifications', 'reminders']:
    cur.execute(f"SELECT count(*) FROM {t}")
    print(f'{t} after: {cur.fetchone()[0]}')

conn.close()
print('\nAll case data cleared successfully!')
