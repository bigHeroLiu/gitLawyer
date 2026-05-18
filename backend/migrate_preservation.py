import sqlite3

db_path = r'c:\Users\MANWAH\Documents\trae_projects\LawyerSystem\backend\legal_ledger.db'
conn = sqlite3.connect(db_path)
cur = conn.cursor()

# Check if property_preservation column already exists
cur.execute("PRAGMA table_info(cases)")
columns = cur.fetchall()
col_names = [c[1] for c in columns]

if 'property_preservation' not in col_names:
    cur.execute("ALTER TABLE cases ADD COLUMN property_preservation TEXT")
    conn.commit()
    print('Added property_preservation column to cases table')
else:
    print('property_preservation column already exists')

# Verify
cur.execute("PRAGMA table_info(cases)")
columns = cur.fetchall()
col_names = [c[1] for c in columns]
print(f'property_preservation in columns: {"property_preservation" in col_names}')

conn.close()
