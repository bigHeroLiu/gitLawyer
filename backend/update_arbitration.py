import sqlite3

db_path = r'c:\Users\MANWAH\Documents\trae_projects\LawyerSystem\backend\legal_ledger.db'
conn = sqlite3.connect(db_path)
cur = conn.cursor()

cur.execute("SELECT name FROM sqlite_master WHERE type='table'")
tables = [r[0] for r in cur.fetchall()]
print(f'Tables: {tables}')

case_table = None
for t in tables:
    if 'case' in t.lower():
        case_table = t
        break

if case_table:
    cur.execute(f"SELECT id, case_number, case_name, case_type FROM {case_table} WHERE case_type='仲裁'")
    rows = cur.fetchall()
    print(f'Found {len(rows)} 仲裁 cases:')
    for r in rows:
        print(f'  {r}')

    cur.execute(f"UPDATE {case_table} SET case_type='诉讼-劳动' WHERE case_type='仲裁'")
    conn.commit()
    print(f'Updated {cur.rowcount} cases')

    cur.execute(f"SELECT count(*) FROM {case_table} WHERE case_type='仲裁'")
    print(f'Remaining 仲裁: {cur.fetchone()[0]}')

    cur.execute(f"SELECT count(*) FROM {case_table} WHERE case_type='诉讼-劳动'")
    print(f'Total 诉讼-劳动: {cur.fetchone()[0]}')
else:
    print('No case table found')

conn.close()
