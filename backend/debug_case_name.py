import os
from app.services.ai_parser import extract_rows_from_excel, extract_case_info_from_row

uploads = r'c:\Users\MANWAH\Documents\trae_projects\LawyerSystem\backend\uploads\temp'
f = '0_诉讼台账（不含经销商）.xls'
fp = os.path.join(uploads, f)
rows = extract_rows_from_excel(fp)

print(f'Parsed {len(rows)} rows from {f}:')
for i, row in enumerate(rows):
    parsed = extract_case_info_from_row(row)
    raw_keys = list(row.keys())
    print(f'Row {i}:')
    print(f'  Raw keys: {raw_keys[:5]}')
    print(f'  case_name = {parsed.get("case_name")}')
    print(f'  summary = {str(parsed.get("summary", ""))[:50]}')
    print(f'  case_number = {parsed.get("case_number")}')
    print()
