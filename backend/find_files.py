import sqlite3, os

db_path = r'c:\Users\MANWAH\Documents\trae_projects\LawyerSystem\backend\legal_ledger.db'
upload_dir = r'c:\Users\MANWAH\Documents\trae_projects\LawyerSystem\backend\uploads'

# Find the actual file paths from the documents table
conn = sqlite3.connect(db_path)
conn.row_factory = sqlite3.Row
cur = conn.cursor()

# Get all document file paths
cur.execute("SELECT id, file_path, document_name FROM documents WHERE ai_parse_status='completed' ORDER BY id DESC")
docs = cur.fetchall()
print('=== Recent Completed Documents ===')
valid_files = []
for d in docs:
    fp = d['file_path']
    exists = os.path.exists(fp)
    print(f'  ID={d["id"]}: name="{d["document_name"]}", path="{fp}", exists={exists}')
    if exists and '.xls' in fp.lower():
        valid_files.append(fp)

conn.close()

# Check the uploads directory structure
print(f'\n=== Upload Dir Structure ===')
for root, dirs, files in os.walk(upload_dir):
    level = root.replace(upload_dir, '').count(os.sep)
    indent = '  ' * level
    print(f'{indent}{os.path.basename(root)}/')
    subindent = '  ' * (level + 1)
    for file in files:
        fp = os.path.join(root, file)
        print(f'{subindent}{file}: {os.path.getsize(fp)} bytes')
