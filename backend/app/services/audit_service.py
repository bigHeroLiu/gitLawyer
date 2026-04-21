from sqlalchemy.orm import Session
from app.models.models import AuditLog
from datetime import datetime, timezone, timedelta

def get_china_time():
    return datetime.now(timezone(timedelta(hours=8)))


class AuditService:
    @staticmethod
    def log(
        db: Session,
        user_id: int,
        action: str,
        entity_type: str,
        entity_id: int,
        case_id: int = None,
        case_number: str = None,
        case_name: str = None,
        field_name: str = None,
        old_value: str = None,
        new_value: str = None,
        description: str = None,
        ip_address: str = None,
        user_agent: str = None
    ):
        log_entry = AuditLog(
            user_id=user_id,
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            case_id=case_id,
            case_number=case_number,
            case_name=case_name,
            field_name=field_name,
            old_value=str(old_value) if old_value is not None else None,
            new_value=str(new_value) if new_value is not None else None,
            description=description,
            ip_address=ip_address,
            user_agent=user_agent,
            created_at=get_china_time()
        )
        db.add(log_entry)
        try:
            db.commit()
        except Exception:
            db.rollback()
            raise
        return log_entry

    @staticmethod
    def log_case_create(
        db: Session,
        user_id: int,
        case_id: int,
        case_number: str,
        case_name: str,
        description: str = None,
        ip_address: str = None
    ):
        return AuditService.log(
            db=db,
            user_id=user_id,
            action="CREATE",
            entity_type="case",
            entity_id=case_id,
            case_id=case_id,
            case_number=case_number,
            case_name=case_name,
            description=description or f"创建案件: {case_name}",
            ip_address=ip_address
        )

    @staticmethod
    def log_case_update(
        db: Session,
        user_id: int,
        case_id: int,
        case_number: str,
        case_name: str,
        field_name: str,
        old_value: any,
        new_value: any,
        ip_address: str = None
    ):
        return AuditService.log(
            db=db,
            user_id=user_id,
            action="UPDATE",
            entity_type="case",
            entity_id=case_id,
            case_id=case_id,
            case_number=case_number,
            case_name=case_name,
            field_name=field_name,
            old_value=old_value,
            new_value=new_value,
            description=f"修改案件 {case_number} 的 {field_name}",
            ip_address=ip_address
        )

    @staticmethod
    def log_case_delete(
        db: Session,
        user_id: int,
        case_id: int,
        case_number: str,
        case_name: str,
        ip_address: str = None
    ):
        return AuditService.log(
            db=db,
            user_id=user_id,
            action="DELETE",
            entity_type="case",
            entity_id=case_id,
            case_id=case_id,
            case_number=case_number,
            case_name=case_name,
            description=f"删除案件: {case_number} - {case_name}",
            ip_address=ip_address
        )
