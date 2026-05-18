import os
from app.services.ai_parser import extract_rows_from_excel, extract_case_info_from_row

uploads = r'c:\Users\MANWAH\Documents\trae_projects\LawyerSystem\backend\uploads\temp'
f = '0_诉讼台账（经销商）.xls'
fp = os.path.join(uploads, f)
rows = extract_rows_from_excel(fp)

print(f'Total rows: {len(rows)}')
for i, row in enumerate(rows):
    print(f'Row {i} raw keys: {list(row.keys())}')
    for k, v in list(row.items())[:8]:
        print(f'  {k} = "{str(v)[:50]}"')
    print()
