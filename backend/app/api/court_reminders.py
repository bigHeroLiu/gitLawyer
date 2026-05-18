from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import User, CourtReminder
from pydantic import BaseModel
from datetime import date
from decimal import Decimal

router = APIRouter()


class CourtReminderCreate(BaseModel):
    court_date: date
    court_name: Optional[str] = None
    handler_id: int
    court_time: Optional[str] = None
    subject_amount: Optional[float] = 0
    case_name: Optional[str] = None
    plaintiff: Optional[str] = None
    defendant: Optional[str] = None


class CourtReminderUpdate(BaseModel):
    court_date: Optional[date] = None
    court_name: Optional[str] = None
    handler_id: Optional[int] = None
    court_time: Optional[str] = None
    subject_amount: Optional[float] = None
    case_name: Optional[str] = None
    plaintiff: Optional[str] = None
    defendant: Optional[str] = None


class CourtReminderResponse(BaseModel):
    id: int
    court_date: date
    court_name: Optional[str]
    handler_id: int
    court_time: Optional[str]
    subject_amount: Optional[float]
    case_name: Optional[str]
    plaintiff: Optional[str]
    defendant: Optional[str]
    is_active: bool
    case_id: Optional[int]
    hearing_status: Optional[str]

    class Config:
        from_attributes = True


@router.get("/", response_model=list[CourtReminderResponse])
def get_court_reminders(
    keyword: Optional[str] = Query(None),
    court_date_from: Optional[date] = Query(None),
    court_date_to: Optional[date] = Query(None),
    handler_id: Optional[int] = Query(None),
    skip: int = Query(0),
    limit: int = Query(100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(CourtReminder).filter(CourtReminder.is_active == True)

    if keyword:
        query = query.filter(
            (CourtReminder.case_name.contains(keyword)) |
            (CourtReminder.court_name.contains(keyword)) |
            (CourtReminder.plaintiff.contains(keyword)) |
            (CourtReminder.defendant.contains(keyword))
        )

    if court_date_from:
        query = query.filter(CourtReminder.court_date >= court_date_from)
    if court_date_to:
        query = query.filter(CourtReminder.court_date <= court_date_to)
    if handler_id:
        query = query.filter(CourtReminder.handler_id == handler_id)

    query = query.order_by(CourtReminder.court_date.asc())
    return query.offset(skip).limit(limit).all()


@router.post("/", response_model=CourtReminderResponse)
def create_court_reminder(
    reminder: CourtReminderCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    db_reminder = CourtReminder(**reminder.dict())
    db.add(db_reminder)
    db.commit()
    db.refresh(db_reminder)
    return db_reminder


@router.put("/{reminder_id}", response_model=CourtReminderResponse)
def update_court_reminder(
    reminder_id: int,
    reminder: CourtReminderUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    db_reminder = db.query(CourtReminder).filter(CourtReminder.id == reminder_id).first()
    if not db_reminder:
        raise HTTPException(status_code=404, detail="开庭提醒不存在")

    update_data = reminder.dict(exclude_unset=True)
    for key, value in update_data.items():
        setattr(db_reminder, key, value)

    db.commit()
    db.refresh(db_reminder)
    return db_reminder


@router.delete("/{reminder_id}")
def delete_court_reminder(
    reminder_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    db_reminder = db.query(CourtReminder).filter(CourtReminder.id == reminder_id).first()
    if not db_reminder:
        raise HTTPException(status_code=404, detail="开庭提醒不存在")

    db_reminder.is_active = False
    db.commit()
    return {"message": "已删除"}
