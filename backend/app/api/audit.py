from typing import Optional, List
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import User, AuditLog

router = APIRouter()


class AuditLogResponse(BaseModel):
    id: int
    user_id: int
    username: Optional[str] = None
    action: str
    entity_type: str
    entity_id: int
    case_id: Optional[int] = None
    case_number: Optional[str] = None
    case_name: Optional[str] = None
    field_name: Optional[str] = None
    old_value: Optional[str] = None
    new_value: Optional[str] = None
    description: Optional[str] = None
    created_at: str

    class Config:
        from_attributes = True


class AuditLogListResponse(BaseModel):
    total: int
    logs: List[AuditLogResponse]


@router.get("/", response_model=AuditLogListResponse)
def get_audit_logs(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    case_id: Optional[int] = None,
    user_id: Optional[int] = None,
    action: Optional[str] = None,
    keyword: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(AuditLog)

    if case_id:
        query = query.filter(AuditLog.case_id == case_id)

    if user_id:
        query = query.filter(AuditLog.user_id == user_id)

    if action:
        query = query.filter(AuditLog.action == action)

    if keyword:
        query = query.filter(
            (AuditLog.case_number.contains(keyword)) |
            (AuditLog.case_name.contains(keyword)) |
            (AuditLog.description.contains(keyword))
        )

    total = query.count()
    logs = query.order_by(AuditLog.created_at.desc()).offset(skip).limit(limit).all()

    result_logs = []
    for log in logs:
        log_dict = {
            "id": log.id,
            "user_id": log.user_id,
            "username": log.user.username if log.user else None,
            "action": log.action,
            "entity_type": log.entity_type,
            "entity_id": log.entity_id,
            "case_id": log.case_id,
            "case_number": log.case_number,
            "case_name": log.case_name,
            "field_name": log.field_name,
            "old_value": log.old_value,
            "new_value": log.new_value,
            "description": log.description,
            "created_at": log.created_at.strftime("%Y-%m-%d %H:%M:%S") if log.created_at else None
        }
        result_logs.append(AuditLogResponse(**log_dict))

    return AuditLogListResponse(total=total, logs=result_logs)


@router.get("/case/{case_id}", response_model=AuditLogListResponse)
def get_case_audit_logs(
    case_id: int,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=200),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    query = db.query(AuditLog).filter(AuditLog.case_id == case_id)
    total = query.count()
    logs = query.order_by(AuditLog.created_at.desc()).offset(skip).limit(limit).all()

    result_logs = []
    for log in logs:
        log_dict = {
            "id": log.id,
            "user_id": log.user_id,
            "username": log.user.username if log.user else None,
            "action": log.action,
            "entity_type": log.entity_type,
            "entity_id": log.entity_id,
            "case_id": log.case_id,
            "case_number": log.case_number,
            "case_name": log.case_name,
            "field_name": log.field_name,
            "old_value": log.old_value,
            "new_value": log.new_value,
            "description": log.description,
            "created_at": log.created_at.strftime("%Y-%m-%d %H:%M:%S") if log.created_at else None
        }
        result_logs.append(AuditLogResponse(**log_dict))

    return AuditLogListResponse(total=total, logs=result_logs)
