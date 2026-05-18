import os, xlrd
uploads = r'c:\Users\MANWAH\Documents\trae_projects\LawyerSystem\backend\uploads\temp'

for f in ['0_诉讼台账（不含经销商）.xls']:
    fp = os.path.join(uploads, f)
    wb = xlrd.open_workbook(fp)
    sheet = wb.sheet_by_index(0)
    print(f'=== {f} ===')
    print(f'Total rows: {sheet.nrows}, Cols: {sheet.ncols}')
    
    valid_data = 0
    for i in range(sheet.nrows):
        vals = sheet.row_values(i)
        col0 = str(vals[0]).strip() if vals[0] else ''
        col1 = str(vals[1]).strip()[:30] if len(vals) > 1 and vals[1] else ''
        has_data = any(str(v).strip() for v in vals)
        if has_data and i > 1:  # skip empty and header rows
            valid_data += 1
        print(f'Row {i}: has_data={has_data}, col0="{col0}", col1="{col1}"')
    print(f'Valid data rows: {valid_data}')
    print()
