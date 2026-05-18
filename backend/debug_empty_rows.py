import os, xlrd
uploads = r'c:\Users\MANWAH\Documents\trae_projects\LawyerSystem\backend\uploads\temp'
f = '0_诉讼台账（不含经销商）.xls'
fp = os.path.join(uploads, f)
wb = xlrd.open_workbook(fp)
sheet = wb.sheet_by_index(0)

print('Rows 18-21:')
for i in range(18, sheet.nrows):
    vals = sheet.row_values(i)
    print(f'Row {i}: {[str(v)[:30] if v else "" for v in vals[:8]]}')
