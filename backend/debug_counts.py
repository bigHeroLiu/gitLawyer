import os
from app.services.ai_parser import extract_rows_from_excel, extract_case_info_from_row, is_valid_case

uploads = r'c:\Users\MANWAH\Documents\trae_projects\LawyerSystem\backend\uploads\temp'
for f in sorted(os.listdir(uploads)):
    if '.xls' in f.lower() and f.startswith('0_'):
        fp = os.path.join(uploads, f)
        rows = extract_rows_from_excel(fp)
        valid = 0
        filtered = []
        for i, row in enumerate(rows):
            parsed = extract_case_info_from_row(row)
            v, reason = is_valid_case(parsed)
            if v:
                valid += 1
            else:
                filtered.append((i, parsed.get('case_name'), parsed.get('case_number'), reason))
        print(f'{f}: total={len(rows)}, valid={valid}, filtered={len(filtered)}')
        for idx, name, num, reason in filtered[:5]:
            print(f'  Row {idx}: name="{name}" num="{num}" -> {reason}')
        if len(filtered) > 5:
            print(f'  ... and {len(filtered)-5} more')
        print()
