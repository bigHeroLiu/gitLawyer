import os, xlrd
from app.services.ai_parser import extract_rows_from_excel, extract_case_info_from_row

uploads = r'c:\Users\MANWAH\Documents\trae_projects\LawyerSystem\backend\uploads\temp'
files = [
    '0_诉讼台账（不含经销商）.xls',
    '0_诉讼台账（经销商）.xls',
    '0_非诉台账.xls',
]

for f in files:
    fp = os.path.join(uploads, f)
    if not os.path.exists(fp):
        continue
    
    # Parse directly with xlrd to get raw data
    wb = xlrd.open_workbook(fp)
    sheet = wb.sheet_by_index(0)
    
    rows = extract_rows_from_excel(fp)
    
    print(f'=== {f} === ({len(rows)} rows)')
    for i, row in enumerate(rows[:3]):
        parsed = extract_case_info_from_row(row)
        print(f'  Row {i}:')
        print(f'    case_name = {parsed.get("case_name")}')
        print(f'    specific_content = {str(parsed.get("specific_content", ""))[:50]}')
        print(f'    summary = {str(parsed.get("summary", ""))[:50]}')
    print()
