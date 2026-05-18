import sqlite3

db_path = r'c:\Users\MANWAH\Documents\trae_projects\LawyerSystem\backend\legal_ledger.db'
conn = sqlite3.connect(db_path)
conn.create_function('length', 1, len)
cur = conn.cursor()

# Fix cases where case_name is generic and summary has real case description
cur.execute("SELECT id, case_name, summary FROM cases WHERE case_type = '诉讼-非经销商' AND is_active = 1")
rows = cur.fetchall()

generic_names = ['合同纠纷', '侵权', '商标无效', '序号', '10', '11', '12', '1', '2', '3', '4', '5', '6', '7', '8', '9']

fixed = 0
skipped = 0
deleted = 0

for case_id, case_name, summary in rows:
    if case_name in generic_names:
        if summary and len(summary) > len(case_name):
            new_name = summary if len(summary) <= 200 else summary[:200]
            cur.execute("UPDATE cases SET case_name = ?, summary = '' WHERE id = ?", (new_name, case_id))
            fixed += 1
            print(f'  Fixed ID={case_id}: "{case_name}" -> "{new_name[:50]}..."')
        else:
            cur.execute("DELETE FROM cases WHERE id = ?", (case_id,))
            deleted += 1
            print(f'  Deleted ID={case_id}: no usable case name')
    else:
        skipped += 1

conn.commit()
print(f'\nResults: fixed={fixed}, skipped={skipped}, deleted={deleted}')

cur.execute("SELECT id, case_name FROM cases WHERE case_type='诉讼-非经销商' AND is_active=1 ORDER BY id")
remaining = cur.fetchall()
print(f'\nFinal 诉讼-非经销商 cases ({len(remaining)} total):')
for r in remaining:
    print(f'  ID={r[0]}: "{r[1][:60]}"')

conn.close()
