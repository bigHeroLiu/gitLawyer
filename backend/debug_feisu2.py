import os
from app.services.ai_parser import extract_rows_from_excel, extract_case_info_from_row

uploads = r'c:\Users\MANWAH\Documents\trae_projects\LawyerSystem\backend\uploads\temp'
f = '0_非诉台账.xls'
fp = os.path.join(uploads, f)
rows = extract_rows_from_excel(fp)

print(f'Parsed {len(rows)} rows:')
for i, row in enumerate(rows):
    name = row.get('具体工作', '')
    print(f'  Row {i}: name="{name}"')
