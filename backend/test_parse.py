import os, win32com.client
uploads = r'c:\Users\MANWAH\Documents\trae_projects\LawyerSystem\backend\uploads\temp'
files = ['0_法务部工作进度一览表-20260427.xls', '0_诉讼台账（劳动）.xls']

xl = win32com.client.Dispatch('Excel.Application')
xl.Visible = False
xl.DisplayAlerts = False

from app.services.ai_parser import extract_rows_from_excel

for f in files:
    fp = os.path.join(uploads, f)
    out = fp.replace('.xls', '_conv.xlsx')
    try:
        wb = xl.Workbooks.Open(fp)
        wb.SaveAs(out, 51)
        wb.Close()
        rows = extract_rows_from_excel(out)
        print(f'{f}: {len(rows)} rows')
        if rows:
            keys = list(rows[0].keys())
            for r in rows[:2]:
                print(f'  {r.get(keys[0], "?")[:50] if keys else "?"}')
    except Exception as e:
        print(f'{f}: ERROR - {e}')

xl.Quit()
