from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import User, Reminder, Notification, Case
from app.schemas.schemas import ReminderResponse
from app.services.reminder_service import ReminderService
from app.services.scheduler import CourtReminderScheduler
from datetime import datetime, timezone, timedelta

router = APIRouter()


def get_china_time():
    return datetime.now(timezone(timedelta(hours=8)))


@router.get("/reminders", response_model=list[ReminderResponse])
def get_my_reminders(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    reminders = db.query(Reminder).filter(
        Reminder.user_id == current_user.id,
        Reminder.is_active == True
    ).all()
    
    result = []
    for reminder in reminders:
        case = db.query(Case).filter(Case.id == reminder.case_id).first()
        reminder_dict = {
            "id": reminder.id,
            "case_id": reminder.case_id,
            "case_number": case.case_number if case else None,
            "case_name": case.case_name if case else None,
            "user_id": reminder.user_id,
            "reminder_type": reminder.reminder_type,
            "deadline": reminder.deadline.strftime('%Y-%m-%d') if reminder.deadline else None,
            "remind_7_days": reminder.remind_7_days,
            "remind_3_days": reminder.remind_3_days,
            "remind_1_day": reminder.remind_1_day,
            "email_sent": reminder.email_sent,
            "wechat_sent": reminder.wechat_sent,
            "enterprise_wechat_sent": reminder.enterprise_wechat_sent,
            "is_active": reminder.is_active,
            "is_completed": reminder.is_completed,
            "completed_at": reminder.completed_at,
            "reminder_count": reminder.reminder_count,
            "created_at": reminder.created_at,
            "updated_at": reminder.updated_at,
        }
        result.append(reminder_dict)
    
    return result


@router.post("/test-court-reminder")
def test_court_reminder(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """测试接口：手动触发开庭提醒检查"""
    CourtReminderScheduler.check_court_dates()
    return {"message": "已触发开庭提醒检查，请查看后端日志和企微群消息"}


@router.post("/test-reminder")
def test_reminder(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """测试接口：发送一条测试企业微信消息"""
    from app.core.config import settings
    if not settings.ENTERPRISE_WECHAT_WEBHOOK_URL:
        return {"message": "未配置企业微信 Webhook URL，请在系统设置中配置"}
    
    test_content = """## 📢 法务台账系统 - 测试消息

这是一条测试消息，用于验证企业微信提醒功能是否正常。

**发送时间：** {now}
**系统状态：** 正常运行

> 如果您收到此消息，说明企业微信提醒功能已配置成功！""".format(
        now=datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    )
    
    success = ReminderService.send_enterprise_wechat(test_content)
    if success:
        return {"message": "测试消息发送成功，请查看企微群"}
    else:
        return {"message": "测试消息发送失败，请检查 Webhook URL 配置"}


@router.get("/upcoming-court-cases")
def get_upcoming_court_cases(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取3天内开庭的案件列表"""
    from datetime import date, timedelta
    
    today = date.today()
    three_days_later = today + timedelta(days=3)
    
    cases = db.query(Case).filter(
        Case.is_active == True,
        Case.first_instance_date >= today,
        Case.first_instance_date <= three_days_later
    ).all()
    
    result = []
    for case in cases:
        days_until = (case.first_instance_date - today).days
        result.append({
            "id": case.id,
            "case_number": case.case_number,
            "case_name": case.case_name,
            "case_type": case.case_type,
            "risk_level": case.risk_level,
            "court_name": case.court_name,
            "case_number_court": case.case_number_court,
            "first_instance_date": case.first_instance_date.strftime('%Y-%m-%d'),
            "days_until_court": days_until,
            "plaintiff": case.plaintiff,
            "defendant": case.defendant,
            "handler_id": case.handler_id,
        })
    
    return {"cases": result, "total": len(result)}


@router.get("/notifications")
def get_my_notifications(
    skip: int = 0,
    limit: int = 50,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    notifications = db.query(Notification).filter(
        Notification.user_id == current_user.id
    ).order_by(Notification.created_at.desc()).offset(skip).limit(limit).all()
    
    unread_count = db.query(Notification).filter(
        Notification.user_id == current_user.id,
        Notification.is_read == False
    ).count()
    
    return {
        "notifications": notifications,
        "unread_count": unread_count
    }


@router.put("/notifications/{notification_id}/read")
def mark_notification_read(
    notification_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    notification = db.query(Notification).filter(
        Notification.id == notification_id,
        Notification.user_id == current_user.id
    ).first()
    
    if not notification:
        return {"message": "通知不存在"}
    
    notification.is_read = True
    notification.read_at = get_china_time()
    db.commit()
    
    return {"message": "已标记为已读"}


@router.put("/reminders/{reminder_id}/complete")
def mark_reminder_complete(
    reminder_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    reminder = db.query(Reminder).filter(
        Reminder.id == reminder_id,
        Reminder.user_id == current_user.id
    ).first()
    
    if not reminder:
        return {"message": "提醒不存在"}
    
    reminder.is_completed = True
    reminder.completed_at = get_china_time()
    db.commit()
    
    return {"message": "已标记完成"}
