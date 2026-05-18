from typing import List, Optional
from sqlalchemy.orm import Session
from app.models.models import Case, CaseProgress, User, CourtReminder
from app.schemas.schemas import CaseCreate, CaseUpdate
from app.services.deadline_calculator import DeadlineCalculator
from app.services.reminder_service import ReminderService
from app.services.audit_service import AuditService
from datetime import date
from dateutil import parser


class CaseService:
    
    DATE_FIELDS = ['filing_date', 'first_instance_date', 'second_instance_date', 
                   'judgment_date', 'evidence_deadline', 'appeal_deadline', 
                   'retrial_deadline', 'execution_deadline', 'closed_date', 'close_date']
    
    @staticmethod
    def _parse_date(value):
        if value is None:
            return None
        if isinstance(value, date):
            return value
        if isinstance(value, str):
            try:
                return parser.parse(value).date()
            except:
                return None
        return None
    
    @staticmethod
    def _clean_case_number(case_number: str) -> str:
        if not case_number:
            return case_number
        cleaned = case_number.strip()
        cleaned = cleaned.replace('\n', '').replace('\r', '').replace('\t', ' ')
        cleaned = ' '.join(cleaned.split())
        return cleaned

    @staticmethod
    def _generate_case_number(db: Session, case_type: str) -> str:
        from sqlalchemy import func
        
        if case_type == '非诉':
            prefix = 'FS'
        else:
            prefix = 'SS'
        
        last_case = db.query(Case).filter(
            Case.case_number.like(f'{prefix}-%')
        ).order_by(Case.id.desc()).first()
        
        if last_case and last_case.case_number:
            try:
                last_num = int(last_case.case_number.split('-')[1])
                new_num = last_num + 1
            except:
                new_num = 1
        else:
            new_num = 1
        
        return f'{prefix}-{new_num}'

    @staticmethod
    def _determine_case_type(case_name: str, case_type: str) -> str:
        if case_name and '经销商' in case_name:
            return '诉讼-经销商'
        return case_type

    @staticmethod
    def create_case(db: Session, case_create: CaseCreate, handler_id: int):
        import logging
        from sqlalchemy.exc import IntegrityError
        logger = logging.getLogger(__name__)
        
        case_data = case_create.dict()
        
        if case_data.get('case_name'):
            case_data['case_type'] = CaseService._determine_case_type(
                case_data['case_name'], 
                case_data.get('case_type', '诉讼-非经销商')
            )
        
        if not case_data.get('case_number') or case_data['case_number'].strip() == '' or case_data['case_number'].strip() == '/':
            case_data['case_number'] = CaseService._generate_case_number(db, case_data.get('case_type', '诉讼-非经销商'))
            logger.info(f"自动生成案号: {case_data['case_number']}")
        
        if case_data.get('case_number'):
            original_number = case_data['case_number']
            case_data['case_number'] = CaseService._clean_case_number(original_number)
            if case_data['case_number'] != original_number:
                logger.info(f"清理案号: '{original_number}' -> '{case_data['case_number']}'")
        
        existing_case = db.query(Case).filter(
            Case.case_number == case_data['case_number']
        ).first()
        
        if existing_case:
            if existing_case.is_active:
                logger.info(f"案号已存在且活跃: {case_data['case_number']} (ID: {existing_case.id})，更新案件数据")
                for key, value in case_data.items():
                    if key != 'case_number' and hasattr(existing_case, key):
                        setattr(existing_case, key, value)
                existing_case.handler_id = handler_id
                db.commit()
                db.refresh(existing_case)
                return existing_case, True
            else:
                logger.info(f"案号已存在但不活跃: {case_data['case_number']} (ID: {existing_case.id})，重新激活")
                existing_case.is_active = True
                existing_case.handler_id = handler_id
                for key, value in case_data.items():
                    if key != 'case_number' and hasattr(existing_case, key):
                        setattr(existing_case, key, value)
                db.commit()
                db.refresh(existing_case)
                return existing_case, True
        
        for field in CaseService.DATE_FIELDS:
            if field in case_data and case_data[field]:
                case_data[field] = CaseService._parse_date(case_data[field])
        
        if case_data.get('subject_amount') and case_data['subject_amount'] >= 5000000:
            case_data['risk_level'] = '重大'
        
        if case_data.get('is_manual_major'):
            case_data['risk_level'] = '重大'
        
        case = Case(
            **case_data,
            handler_id=handler_id
        )
        
        deadlines = DeadlineCalculator.calculate_case_deadlines(case)
        for field, value in deadlines.items():
            setattr(case, field, value)
        
        try:
            db.add(case)
            db.commit()
            db.refresh(case)
            
            ReminderService.create_reminders_for_case(db, case, handler_id)
            
            CaseService._sync_court_reminders_from_case(db, case)
            
            AuditService.log_case_create(
                db=db,
                user_id=handler_id,
                case_id=case.id,
                case_number=case.case_number,
                case_name=case.case_name,
                description=f"创建案件: {case.case_name}",
            )
            
            logger.info(f"新案件创建成功: ID={case.id}, 案号={case.case_number}")
            
            return case, True
        except IntegrityError as e:
            db.rollback()
            logger.warning(f"案号冲突，尝试获取已存在的案件: {case_data['case_number']}")
            existing_case = db.query(Case).filter(
                Case.case_number == case_data['case_number']
            ).first()
            if existing_case:
                if not existing_case.is_active:
                    existing_case.is_active = True
                    existing_case.handler_id = handler_id
                for key, value in case_data.items():
                    if key != 'case_number' and hasattr(existing_case, key):
                        setattr(existing_case, key, value)
                db.commit()
                db.refresh(existing_case)
                AuditService.log(
                    db=db,
                    user_id=handler_id,
                    action="UPDATE",
                    entity_type="case",
                    entity_id=existing_case.id,
                    case_id=existing_case.id,
                    case_number=existing_case.case_number,
                    case_name=existing_case.case_name,
                    description=f"更新已有案件: {existing_case.case_name}",
                )
                return existing_case, True
            raise
    
    @staticmethod
    def update_case(db: Session, case_id: int, case_update: CaseUpdate, user: User):
        case = db.query(Case).filter(Case.id == case_id).first()
        if not case:
            return None
        
        if user.id != case.handler_id and user.role != "部门负责人":
            return None
        
        update_data = case_update.dict(exclude_unset=True)
        
        old_values = {}
        for field, value in update_data.items():
            if field in CaseService.DATE_FIELDS and value:
                value = CaseService._parse_date(value)
            old_values[field] = getattr(case, field, None)
            setattr(case, field, value)
        
        if update_data.get('subject_amount') and update_data['subject_amount'] >= 5000000:
            case.risk_level = '重大'
        
        if update_data.get('is_manual_major'):
            case.risk_level = '重大'
        
        deadlines = DeadlineCalculator.calculate_case_deadlines(case)
        for field, value in deadlines.items():
            if value:
                setattr(case, field, value)
        
        db.commit()
        db.refresh(case)

        try:
            for field, new_value in update_data.items():
                old_value = old_values.get(field)
                if old_value != new_value:
                    AuditService.log_case_update(
                        db=db,
                        user_id=user.id,
                        case_id=case.id,
                        case_number=case.case_number,
                        case_name=case.case_name,
                        field_name=field,
                        old_value=old_value,
                        new_value=new_value
                    )
        except Exception as e:
            import logging
            logger = logging.getLogger(__name__)
            logger.warning(f"审计日志记录失败: {e}")

        try:
            for field, new_value in update_data.items():
                old_value = old_values.get(field)
                if field in CaseService.DATE_FIELDS and old_value != new_value and new_value is not None:
                    ReminderService.update_case_reminders(db, case.id, case.handler_id)
                    break
        except Exception as e:
            logger.warning(f"提醒更新失败: {e}")

        # 同步开庭日期到开庭提醒表
        CaseService._sync_court_reminders_from_update(db, case, update_data, old_values)

        return case
    
    @staticmethod
    def get_cases(
        db: Session,
        user: User,
        case_type: Optional[str] = None,
        risk_level: Optional[str] = None,
        stage: Optional[str] = None,
        keyword: Optional[str] = None,
        handler: Optional[str] = None,
        skip: int = 0,
        limit: int = 100
    ):
        query = db.query(Case).filter(Case.is_active == True)
        
        if user.role == "承办人":
            query = query.filter(Case.handler_id == user.id)
        elif user.role == "管理层":
            query = query.filter(Case.risk_level == "重大")
        
        if case_type:
            query = query.filter(Case.case_type == case_type)
        if risk_level:
            query = query.filter(Case.risk_level == risk_level)
        if stage:
            query = query.filter(Case.stage == stage)
        if handler:
            query = query.filter(Case.handlers.contains(handler))
        if keyword:
            keyword_clean = keyword.strip().replace(' ', '').replace('[', '[').replace(']', ']')
            query = query.filter(
                (Case.case_name.contains(keyword)) |
                (Case.case_number.contains(keyword)) |
                (Case.case_number.contains(keyword.replace('[', '【').replace(']', '】'))) |
                (Case.case_number.contains(keyword.replace(' ', ''))) |
                (Case.case_name.contains(keyword.replace(' ', '')))
            )
        
        total = query.count()
        cases = query.offset(skip).limit(limit).all()
        
        return cases, total
    
    @staticmethod
    def get_case_by_id(db: Session, case_id: int, user: User):
        case = db.query(Case).filter(Case.id == case_id).first()
        
        if not case:
            return None
        
        if user.role == "承办人" and case.handler_id != user.id:
            return None
        
        if user.role == "管理层" and case.risk_level != "重大":
            return None
        
        return case
    
    @staticmethod
    def _sync_court_reminders_from_case(db: Session, case: Case):
        """从案件的开庭日期同步到开庭提醒表"""
        # 获取案件的所有开庭日期
        court_dates = []
        if case.first_instance_date:
            court_dates.append(('first_instance_date', case.first_instance_date, '一审'))
        if case.second_instance_date:
            court_dates.append(('second_instance_date', case.second_instance_date, '二审'))
        if case.retrial_date:
            court_dates.append(('retrial_date', case.retrial_date, '再审'))
        
        # 按日期排序，取最新的一个
        if court_dates:
            court_dates.sort(key=lambda x: x[1])  # 按日期排序
            latest_date_info = court_dates[-1]  # 取最新的日期
            field_name, court_date, hearing_status = latest_date_info
            
            # 查找是否已存在该案件的提醒
            existing = db.query(CourtReminder).filter(
                CourtReminder.case_id == case.id,
                CourtReminder.is_active == True
            ).first()
            
            if existing:
                # 更新已有提醒
                existing.court_date = court_date
                existing.hearing_status = hearing_status
                existing.court_name = case.court_name
                existing.subject_amount = case.subject_amount or 0
                existing.plaintiff = case.plaintiff
                existing.defendant = case.defendant
                existing.case_name = case.case_name
            else:
                # 创建新提醒
                new_reminder = CourtReminder(
                    court_date=court_date,
                    court_name=case.court_name,
                    handler_id=case.handler_id,
                    subject_amount=case.subject_amount or 0,
                    case_name=case.case_name,
                    plaintiff=case.plaintiff,
                    defendant=case.defendant,
                    case_id=case.id,
                    hearing_status=hearing_status
                )
                db.add(new_reminder)
        else:
            # 如果案件没有开庭日期，删除对应的提醒
            existing = db.query(CourtReminder).filter(
                CourtReminder.case_id == case.id,
                CourtReminder.is_active == True
            ).first()
            if existing:
                existing.is_active = False
    
    @staticmethod
    def _sync_court_reminders_from_update(db: Session, case: Case, update_data: dict, old_values: dict):
        """从案件的开庭日期更新同步到开庭提醒表"""
        # 检查是否修改了开庭日期字段
        court_fields = ['first_instance_date', 'second_instance_date', 'retrial_date']
        has_court_date_change = any(field in update_data for field in court_fields)
        
        if has_court_date_change:
            # 重新同步整个案件的开庭提醒
            CaseService._sync_court_reminders_from_case(db, case)
    
    @staticmethod
    def add_progress(
        db: Session,
        case_id: int,
        progress_data: dict,
        user_id: int
    ):
        case = db.query(Case).filter(Case.id == case_id).first()
        if not case:
            return None
        
        previous_content = None
        if case.current_status:
            previous_content = case.current_status
        
        progress = CaseProgress(
            case_id=case_id,
            progress_date=progress_data.get('progress_date', date.today()),
            stage=progress_data.get('stage'),
            content=progress_data['content'],
            previous_content=previous_content,
            mentioned_users=progress_data.get('mentioned_users'),
            created_by=user_id
        )
        
        db.add(progress)
        
        case.current_status = progress_data['content']
        if progress_data.get('stage'):
            case.stage = progress_data['stage']
        
        db.commit()
        db.refresh(progress)
        
        return progress
    
    @staticmethod
    def get_case_progress(db: Session, case_id: int):
        return db.query(CaseProgress).filter(
            CaseProgress.case_id == case_id
        ).order_by(CaseProgress.progress_date.desc()).all()
    
    @staticmethod
    def delete_case(db: Session, case_id: int, user: User):
        case = db.query(Case).filter(Case.id == case_id).first()
        
        if not case:
            return False
        
        if user.role != "部门负责人":
            return False
        
        case.is_active = False
        db.commit()

        try:
            AuditService.log_case_delete(
                db=db,
                user_id=user.id,
                case_id=case.id,
                case_number=case.case_number,
                case_name=case.case_name
            )
        except Exception as e:
            logger.warning(f"审计日志记录失败: {e}")
        
        return True
    
    @staticmethod
    def delete_cases(db: Session, case_ids: List[int], user: User):
        if user.role != "部门负责人":
            return False, 0
        
        deleted_count = 0
        for case_id in case_ids:
            case = db.query(Case).filter(Case.id == case_id).first()
            if case:
                case.is_active = False
                try:
                    AuditService.log_case_delete(
                        db=db,
                        user_id=user.id,
                        case_id=case.id,
                        case_number=case.case_number,
                        case_name=case.case_name
                    )
                except Exception as e:
                    logger.warning(f"审计日志记录失败: {e}")
                deleted_count += 1
        
        if deleted_count > 0:
            db.commit()
        
        return True, deleted_count
