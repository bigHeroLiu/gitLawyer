from app.services.ai_parser import match_field_name

tests = ['案件名称', '案件简述', '案件', '案件名称', '案由', '具体工作']
for t in tests:
    result = match_field_name(t)
    print(f'match_field_name("{t}") = {result}')
