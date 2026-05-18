import os
from app.services.ai_parser import extract_rows_from_excel

uploads = r'c:\Users\MANWAH\Documents\trae_projects\LawyerSystem\backend\uploads\temp'
for f in ['0_诉讼台账（不含经销商）.xls', '0_非诉台账.xls']:
    fp = os.path.join(uploads, f)
    if not os.path.exists(fp):
        continue
    rows = extract_rows_from_excel(fp)
    print(f'=== {f} === ({len(rows)} rows)')
    if rows:
        print(f'  Headers: {list(rows[0].keys())}')
        print(f'  First row values:')
        for k, v in list(rows[0].items())[:10]:
            print(f'    {k} = "{v}"')
    print()
