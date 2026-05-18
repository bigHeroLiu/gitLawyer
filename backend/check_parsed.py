import sqlite3, json

db_path = r'c:\Users\MANWAH\Documents\trae_projects\LawyerSystem\backend\legal_ledger.db'
conn = sqlite3.connect(db_path)
conn.row_factory = sqlite3.Row
cur = conn.cursor()

# Check ai_parse_result column
cur.execute("SELECT id, document_name, ai_parse_status, length(ai_parse_result) as result_len FROM documents ORDER BY id DESC LIMIT 10")
docs = cur.fetchall()
print('=== Recent Documents with ai_parse_result ===')
for d in docs:
    print(f'  ID={d["id"]}: name="{d["document_name"]}", status={d["ai_parse_status"]}, result_len={d["result_len"]}')

# Get the latest parsed document
cur.execute("SELECT id, document_name, ai_parse_result FROM documents WHERE ai_parse_status='completed' AND ai_parse_result IS NOT NULL ORDER BY id DESC LIMIT 1")
doc = cur.fetchone()
if doc:
    print(f'\n=== Latest Parsed: {doc["document_name"]} ===')
    try:
        data = json.loads(doc['ai_parse_result'])
        if isinstance(data, dict) and 'cases' in data:
            cases = data['cases']
        else:
            cases = data if isinstance(data, list) else []
        print(f'  Parsed {len(cases)} cases')
        for i, c in enumerate(cases[:3]):
            print(f'    Case {i}: case_name="{c.get("case_name")}", case_number="{c.get("case_number")}"')
    except Exception as e:
        print(f'  Error: {e}')
        print(f'  Raw: {str(doc["ai_parse_result"])[:200]}')

conn.close()
