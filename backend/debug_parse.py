import os, json
from app.services.ai_parser import extract_rows_from_excel, extract_case_info_from_row, is_valid_case

uploads = r'c:\Users\MANWAH\Documents\trae_projects\LawyerSystem\backend\uploads\temp'
# Test with the latest uploaded files
for f in ['0_诉讼台账（不含经销商）.xls', '0_非诉台账.xls']:
    fp = os.path.join(uploads, f)
    if not os.path.exists(fp):
        continue
    rows = extract_rows_from_excel(fp)
    print(f'=== {f} === ({len(rows)} raw rows)')
    for i, row in enumerate(rows[:3]):
        parsed = extract_case_info_from_row(row)
        valid, reason = is_valid_case(parsed)
        print(f'  Row {i}: valid={valid}, reason={reason}')
        print(f'    case_name={parsed.get("case_name")}')
        print(f'    case_number={parsed.get("case_number")}')
        print(f'    keys={list(parsed.keys())}')
    print()
