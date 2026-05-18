import threading
import time
import schedule
from datetime import date, timedelta
from sqlalchemy.orm import Session
from app.core.database import SessionLocal
from app.models.models import Case, User
from app.services.reminder_service import ReminderService


class CourtReminderScheduler:
    """
    定时任务调度器：每天检查3天内开庭的案件并发送企业微信提醒
    """
    
    @staticmethod
    def check_court_dates():
        """检查3天内开庭的案件并发送提醒"""
        db: Session = SessionLocal()
        try:
            today = date.today()
            three_days_later = today + timedelta(days=3)
            
            # 查询3天内有开庭日期的案件
            cases = db.query(Case).filter(
                Case.is_active == True,
                Case.first_instance_date >= today,
                Case.first_instance_date <= three_days_later
            ).all()
            
            if not cases:
                print(f"[{date.today()}] 没有3天内开庭的案件")
                return
            
            print(f"[{date.today()}] 发现 {len(cases)} 个3天内开庭的案件")
            
            # 构建所有开庭信息的汇总消息
            summary_lines = [f"## 🔔 开庭提醒（3天内）\n"]
            summary_lines.append(f"**查询日期：** {today.strftime('%Y年%m月%d日')}")
            summary_lines.append(f"**开庭案件数：** {len(cases)}\n")
            
            personal_messages = []
            
            for case in cases:
                days_until_court = (case.first_instance_date - today).days
                
                if days_until_court == 0:
                    urgency = "🚨 **今日开庭**"
                elif days_until_court == 1:
                    urgency = "⚠️ **明日开庭**"
                else:
                    urgency = f"📅 **{days_until_court}天后开庭**"
                
                summary_lines.append(f"> {urgency}\n")
                summary_lines.append(f"- **案件名称：** {case.case_name}")
                summary_lines.append(f"- **案件编号：** {case.case_number}")
                summary_lines.append(f"- **案件类型：** {case.case_type}")
                summary_lines.append(f"- **风险等级：** {case.risk_level}")
                summary_lines.append(f"- **法院：** {case.court_name or '未填写'}")
                summary_lines.append(f"- **案号：** {case.case_number_court or '未填写'}")
                summary_lines.append(f"- **开庭日期：** {case.first_instance_date.strftime('%Y年%m月%d日')}")
                summary_lines.append(f"- **原告：** {case.plaintiff or '未填写'}")
                summary_lines.append(f"- **被告：** {case.defendant or '未填写'}")
                summary_lines.append("")
                
                # 获取承办人信息并准备个人提醒
                handler = db.query(User).filter(User.id == case.handler_id).first()
                if handler:
                    personal_msg = f"""## {urgency}

**案件名称：** {case.case_name}
**案件编号：** {case.case_number}
**开庭日期：** {case.first_instance_date.strftime('%Y年%m月%d日')}
**法院：** {case.court_name or '未填写'}
**案号：** {case.case_number_court or '未填写'}

> ⏰ 请及时做好出庭准备"""
                    personal_messages.append(personal_msg)
            
            # 发送汇总消息到群
            summary_content = "\n".join(summary_lines)
            ReminderService.send_enterprise_wechat(summary_content)
            
            # 发送个人提醒
            for msg in personal_messages:
                ReminderService.send_enterprise_wechat(msg)
            
            print(f"成功发送 {len(cases)} 条开庭提醒")
            
        except Exception as e:
            print(f"检查开庭日期失败: {e}")
            import traceback
            traceback.print_exc()
        finally:
            db.close()
    
    @staticmethod
    def check_deadlines():
        """检查即将到期的案件并发送提醒"""
        ReminderService.check_and_send_reminders(SessionLocal())
    
    @staticmethod
    def start_scheduler():
        """启动定时任务"""
        # 每天早上9点检查开庭日期
        schedule.every().day.at("09:00").do(CourtReminderScheduler.check_court_dates)
        # 每4小时检查一次期限提醒
        schedule.every(4).hours.do(CourtReminderScheduler.check_deadlines)
        
        print("定时任务调度器已启动")
        print("  - 每天 09:00 检查3天内开庭案件")
        print("  - 每4小时检查一次期限提醒")
        print("  - 启动时立即执行一次检查")
        
        # 在后台线程运行
        def run_schedule():
            # 启动时立即执行一次检查
            CourtReminderScheduler.check_court_dates()
            
            while True:
                schedule.run_pending()
                time.sleep(60)  # 每分钟检查一次
        
        thread = threading.Thread(target=run_schedule, daemon=True)
        thread.start()
        
        return thread
