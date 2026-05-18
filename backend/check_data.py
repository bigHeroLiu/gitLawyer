import sqlite3

db_path = r'c:\Users\MANWAH\Documents\trae_projects\LawyerSystem\backend\legal_ledger.db'
conn = sqlite3.connect(db_path)
cur = conn.cursor()

# Check existing documents
cur.execute("SELECT id, case_id, document_name, document_type, ai_parse_status FROM documents ORDER BY id DESC LIMIT 10")
docs = cur.fetchall()
print('=== Recent Documents ===')
for d in docs:
    print(f'  ID={d[0]}, case_id={d[1]}, name="{d[2]}", type={d[3]}, status={d[4]}')

# Check existing cases by type
cur.execute("SELECT case_type, count(*) FROM cases WHERE is_active=1 GROUP BY case_type")
print('\n=== Cases by Type ===')
for r in cur.fetchall():
    print(f'  {r[0]}: {r[1]}')

# Check the uploads directory
import os
upload_dir = r'c:\Users\MANWAH\Documents\trae_projects\LawyerSystem\backend\uploads\temp'
if os.path.exists(upload_dir):
    files = os.listdir(upload_dir)
    print(f'\n=== Upload Temp Files ({len(files)}) ===')
    for f in files:
        fp = os.path.join(upload_dir, f)
        print(f'  {f}: {os.path.getsize(fp)} bytes')
else:
    print('\n=== Upload Temp Directory Not Found ===')

conn.close()
