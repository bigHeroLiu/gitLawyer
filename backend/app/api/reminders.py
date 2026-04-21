from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import User, Reminder, Notification, Case
from app.schemas.schemas import ReminderResponse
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
