import os, xlrd
uploads = r'c:\Users\MANWAH\Documents\trae_projects\LawyerSystem\backend\uploads\temp'

# Check 诉讼台账（不含经销商）.xls
f = '0_诉讼台账（不含经销商）.xls'
fp = os.path.join(uploads, f)
wb = xlrd.open_workbook(fp)
sheet = wb.sheet_by_index(0)
print(f'=== {f} ===')
print(f'Rows: {sheet.nrows}, Cols: {sheet.ncols}')
for i in range(min(8, sheet.nrows)):
    vals = sheet.row_values(i)
    print(f'Row {i}: {[str(v)[:30] if v else "" for v in vals[:8]]}')

print()

# Check 非诉台账.xls
f = '0_非诉台账.xls'
fp = os.path.join(uploads, f)
wb = xlrd.open_workbook(fp)
sheet = wb.sheet_by_index(0)
print(f'=== {f} ===')
print(f'Rows: {sheet.nrows}, Cols: {sheet.ncols}')
for i in range(min(8, sheet.nrows)):
    vals = sheet.row_values(i)
    print(f'Row {i}: {[str(v)[:30] if v else "" for v in vals[:8]]}')

print()

# Check 经销商
f = '0_诉讼台账（经销商）.xls'
fp = os.path.join(uploads, f)
wb = xlrd.open_workbook(fp)
sheet = wb.sheet_by_index(0)
print(f'=== {f} ===')
print(f'Rows: {sheet.nrows}, Cols: {sheet.ncols}')
for i in range(min(10, sheet.nrows)):
    vals = sheet.row_values(i)
    print(f'Row {i}: {[str(v)[:30] if v else "" for v in vals[:8]]}')
