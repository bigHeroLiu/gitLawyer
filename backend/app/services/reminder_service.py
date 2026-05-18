from datetime import date, timedelta
from typing import List, Optional
from sqlalchemy.orm import Session
from app.models.models import Case, Reminder, User, Notification
from app.services.deadline_calculator import DeadlineCalculator
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
import httpx
from app.core.config import settings


class ReminderService:
    
    @staticmethod
    def create_reminders_for_case(db: Session, case: Case, user_id: int):
        db.query(Reminder).filter(Reminder.case_id == case.id).delete()
        
        deadlines = [
            ('filing_date', '立案日期', case.filing_date),
            ('first_instance_date', '一审日期', case.first_instance_date),
            ('second_instance_date', '二审日期', case.second_instance_date),
            ('retrial_date', '再审日期', case.retrial_date),
            ('evidence_deadline', '举证期限', case.evidence_deadline),
            ('appeal_deadline', '上诉期限', case.appeal_deadline),
            ('retrial_deadline', '再审申请期限', case.retrial_deadline),
            ('execution_deadline', '执行期限', case.execution_deadline),
            ('closed_date', '结案日期', case.closed_date),
        ]
        
        for deadline_type, deadline_name, deadline_date in deadlines:
            if deadline_date:
                reminder = Reminder(
                    case_id=case.id,
                    user_id=user_id,
                    reminder_type=f"{deadline_name}提醒",
                    deadline=deadline_date,
                    remind_7_days=True,
                    remind_3_days=True,
                    remind_1_day=True
                )
                db.add(reminder)
        
        db.commit()
    
    @staticmethod
    def update_case_reminders(db: Session, case_id: int, user_id: int):
        case = db.query(Case).filter(Case.id == case_id).first()
        if case:
            ReminderService.create_reminders_for_case(db, case, user_id)
    
    @staticmethod
    def check_and_send_reminders(db: Session):
        today = date.today()
        
        reminders = db.query(Reminder).filter(
            Reminder.is_active == True,
            Reminder.deadline >= today
        ).all()
        
        for reminder in reminders:
            days_remaining = (reminder.deadline - today).days
            
            should_remind = False
            if days_remaining == 7 and reminder.remind_7_days and not reminder.email_sent:
                should_remind = True
            elif days_remaining == 3 and reminder.remind_3_days and not reminder.email_sent:
                should_remind = True
            elif days_remaining == 1 and reminder.remind_1_day and not reminder.email_sent:
                should_remind = True
            
            if should_remind:
                ReminderService.send_reminder(db, reminder)
    
    @staticmethod
    def send_reminder(db: Session, reminder: Reminder):
        case = db.query(Case).filter(Case.id == reminder.case_id).first()
        user = db.query(User).filter(User.id == reminder.user_id).first()
        
        if not case or not user:
            return
        
        days_remaining = (reminder.deadline - date.today()).days
        message = f"""
案件名称：{case.case_name}
案件编号：{case.case_number}
提醒类型：{reminder.reminder_type}
截止日期：{reminder.deadline}
剩余天数：{days_remaining}天

请及时处理相关事项。
        """
        
        if user.email and settings.SMTP_HOST:
            ReminderService.send_email(
                user.email,
                f"【法务台账系统】{reminder.reminder_type}提醒",
                message
            )
            reminder.email_sent = True
        
        if settings.ENTERPRISE_WECHAT_WEBHOOK_URL:
            ReminderService.send_enterprise_wechat(
                f"【{reminder.reminder_type}提醒】\n{message}"
            )
            reminder.enterprise_wechat_sent = True
        
        notification = Notification(
            user_id=user.id,
            title=f"{reminder.reminder_type}提醒",
            content=message,
            notification_type="deadline_reminder"
        )
        db.add(notification)
        
        db.commit()
    
    @staticmethod
    def send_email(to_email: str, subject: str, content: str):
        try:
            msg = MIMEMultipart()
            msg['From'] = settings.EMAILS_FROM_EMAIL
            msg['To'] = to_email
            msg['Subject'] = subject
            
            msg.attach(MIMEText(content, 'plain', 'utf-8'))
            
            with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
                server.starttls()
                server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
                server.send_message(msg)
            
            return True
        except Exception as e:
            print(f"发送邮件失败: {e}")
            return False
    
    @staticmethod
    def send_enterprise_wechat(content: str):
        """发送企业微信消息到所有配置的 Webhook"""
        from app.core.config import settings
        import json as json_module
        
        webhooks = []
        if settings.ENTERPRISE_WECHAT_WEBHOOK_URL:
            webhooks.append(settings.ENTERPRISE_WECHAT_WEBHOOK_URL)
        if settings.ENTERPRISE_WECHAT_WEBHOOK_URL_2:
            webhooks.append(settings.ENTERPRISE_WECHAT_WEBHOOK_URL_2)
        
        if not webhooks:
            return False
        
        all_success = True
        for webhook_url in webhooks:
            try:
                # Try markdown first
                data = {
                    "msgtype": "markdown",
                    "markdown": {
                        "content": content
                    }
                }
                
                with httpx.Client() as client:
                    response = client.post(webhook_url, json=data)
                    result = json_module.loads(response.text)
                    
                    if result.get("errcode") == 93017:
                        # Fallback to text if markdown not supported
                        data = {
                            "msgtype": "text",
                            "text": {
                                "content": content
                            }
                        }
                        response = client.post(webhook_url, json=data)
                        result = json_module.loads(response.text)
                    
                    if result.get("errcode") != 0:
                        all_success = False
                        print(f"发送到 {webhook_url} 失败: {response.text}")
            except Exception as e:
                all_success = False
                print(f"发送企业微信消息失败: {e}")
        
        return all_success
    
    @staticmethod
    def send_wechat(content: str):
        if not settings.WECHAT_WEBHOOK_URL:
            return False
        
        try:
            data = {
                "msgtype": "text",
                "text": {
                    "content": content
                }
            }
            
            with httpx.Client() as client:
                response = client.post(
                    settings.WECHAT_WEBHOOK_URL,
                    json=data
                )
                return response.status_code == 200
        except Exception as e:
            print(f"发送微信消息失败: {e}")
            return False
