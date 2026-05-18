import os
from app.services.ai_parser import extract_rows_from_excel

uploads = r'c:\Users\MANWAH\Documents\trae_projects\LawyerSystem\backend\uploads\temp'
f = '0_诉讼台账（不含经销商）.xls'
fp = os.path.join(uploads, f)
rows = extract_rows_from_excel(fp)

print(f'Parsed {len(rows)} rows:')
for i, row in enumerate(rows):
    name = row.get('案件名称', '')
    num = row.get('编号', '')
    print(f'  Row {i}: num="{num}" name="{name}"')
