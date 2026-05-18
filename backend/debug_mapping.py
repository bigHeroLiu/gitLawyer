import os
from app.services.ai_parser import extract_rows_from_excel, extract_case_info_from_row, FIELD_MAPPINGS

uploads = r'c:\Users\MANWAH\Documents\trae_projects\LawyerSystem\backend\uploads\temp'
f = '0_诉讼台账（经销商）.xls'
fp = os.path.join(uploads, f)
rows = extract_rows_from_excel(fp)

# Test first row
row = rows[0]
print(f'Raw keys: {list(row.keys())}')

# Check field mapping
for field, aliases in FIELD_MAPPINGS.items():
    for key in row.keys():
        if key in aliases:
            print(f'{field} <- {key} = {row[key][:50] if row[key] else ""}')
            break

print()
parsed = extract_case_info_from_row(row)
print(f'Parsed:')
for k, v in parsed.items():
    if not k.startswith('_'):
        print(f'  {k} = {str(v)[:50]}')
