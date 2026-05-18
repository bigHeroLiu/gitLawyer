import os, xlrd
from app.services.ai_parser import extract_rows_from_excel, extract_case_info_from_row, is_valid_case

uploads = r'c:\Users\MANWAH\Documents\trae_projects\LawyerSystem\backend\uploads\temp'

# Check each file
for f in ['0_诉讼台账（不含经销商）.xls', '0_诉讼台账（经销商）.xls', '0_非诉台账.xls']:
    fp = os.path.join(uploads, f)
    rows = extract_rows_from_excel(fp)
    
    print(f'=== {f} === ({len(rows)} parsed rows)')
    valid_count = 0
    filtered_detail = []
    
    for i, row in enumerate(rows):
        parsed = extract_case_info_from_row(row)
        v, reason = is_valid_case(parsed)
        if v:
            valid_count += 1
        else:
            filtered_detail.append((i, parsed.get('case_name', '')[:30], parsed.get('case_number', '')[:30], reason))
    
    print(f'Valid: {valid_count}, Filtered: {len(filtered_detail)}')
    
    for idx, name, num, reason in filtered_detail:
        print(f'  Row {idx}: name="{name}" num="{num}" -> {reason}')
    
    print()
