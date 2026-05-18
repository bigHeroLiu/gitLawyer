import os, xlrd
uploads = r'c:\Users\MANWAH\Documents\trae_projects\LawyerSystem\backend\uploads\temp'

f = '0_诉讼台账（经销商）.xls'
fp = os.path.join(uploads, f)
wb = xlrd.open_workbook(fp)
sheet = wb.sheet_by_index(0)

print(f'Total rows: {sheet.nrows}')
for i in range(sheet.nrows):
    vals = sheet.row_values(i)
    col0 = str(vals[0]).strip() if vals[0] else ''
    col1 = str(vals[1]).strip()[:30] if len(vals) > 1 and vals[1] else ''
    col2 = str(vals[2]).strip()[:20] if len(vals) > 2 and vals[2] else ''
    print(f'Row {i}: col0="{col0}" col1="{col1}" col2="{col2}"')
