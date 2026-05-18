import os, xlrd
uploads = r'c:\Users\MANWAH\Documents\trae_projects\LawyerSystem\backend\uploads\temp'
f = '0_诉讼台账（不含经销商）.xls'
fp = os.path.join(uploads, f)
wb = xlrd.open_workbook(fp)
sheet = wb.sheet_by_index(0)
print(f'Sheet: {sheet.name}, rows={sheet.nrows}, cols={sheet.ncols}')
for i in range(min(5, sheet.nrows)):
    vals = sheet.row_values(i)
    print(f'Row {i}: {vals[:10]}')
