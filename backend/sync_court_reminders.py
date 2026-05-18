import sqlite3

db_path = r'c:\Users\MANWAH\Documents\trae_projects\LawyerSystem\backend\legal_ledger.db'
conn = sqlite3.connect(db_path)
cur = conn.cursor()

# 先清空现有的 court_reminders 数据
cur.execute("DELETE FROM court_reminders")
print('Cleared existing court_reminders')

# 获取所有有开庭日期的案件
cur.execute("""
    SELECT id, case_name, court_name, handler_id, subject_amount, plaintiff, defendant,
           first_instance_date, second_instance_date, retrial_date
    FROM cases 
    WHERE is_active = 1
    AND (first_instance_date IS NOT NULL OR second_instance_date IS NOT NULL OR retrial_date IS NOT NULL)
""")
cases = cur.fetchall()

print(f'Found {len(cases)} cases with court dates')

for case in cases:
    case_id, case_name, court_name, handler_id, subject_amount, plaintiff, defendant, \
    first_date, second_date, retrial_date = case
    
    # 取最新的开庭日期
    court_dates = []
    if first_date:
        court_dates.append((first_date, '一审'))
    if second_date:
        court_dates.append((second_date, '二审'))
    if retrial_date:
        court_dates.append((retrial_date, '再审'))
    
    if court_dates:
        court_dates.sort(key=lambda x: x[0])
        latest_date, hearing_status = court_dates[-1]
        
        cur.execute("""
            INSERT INTO court_reminders 
            (court_date, court_name, handler_id, subject_amount, case_name, plaintiff, defendant, 
             case_id, hearing_status, is_active)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 1)
        """, (latest_date, court_name, handler_id, subject_amount, case_name, 
              plaintiff, defendant, case_id, hearing_status))
        print(f'  Added: {case_name} - {latest_date} ({hearing_status})')

conn.commit()
print(f'\nDone! Migrated {len(cases)} cases to court_reminders')

# Verify
cur.execute("SELECT count(*) FROM court_reminders WHERE is_active = 1")
print(f'Active court_reminders: {cur.fetchone()[0]}')

conn.close()
