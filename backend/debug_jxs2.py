import os
from app.services.ai_parser import extract_rows_from_excel, extract_case_info_from_row

uploads = r'c:\Users\MANWAH\Documents\trae_projects\LawyerSystem\backend\uploads\temp'
f = '0_诉讼台账（经销商）.xls'
fp = os.path.join(uploads, f)
rows = extract_rows_from_excel(fp)

print(f'Total rows: {len(rows)}')
for i, row in enumerate(rows):
    parsed = extract_case_info_from_row(row)
    print(f'Row {i}:')
    print(f'  Raw keys: {list(row.keys())[:5]}')
    print(f'  case_number={parsed.get("case_number")}')
    print(f'  case_name={parsed.get("case_name")}')
    print(f'  plaintiff={parsed.get("plaintiff")}')
    print(f'  defendant={parsed.get("defendant")}')
    print()
