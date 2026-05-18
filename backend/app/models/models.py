from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, Date, ForeignKey, Numeric, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy import Enum as SQLEnum
import enum

Base = declarative_base()


class CaseType(enum.Enum):
    NON_LITIGATION = "非诉"
    LITIGATION_NON_DEALER = "诉讼-非经销商"
    LITIGATION_DEALER = "诉讼-经销商"
    LITIGATION_LABOR = "诉讼-劳动"
    INTELLECTUAL_PROPERTY = "知识产权"


class RiskLevel(enum.Enum):
    MAJOR = "重大"
    ORDINARY = "普通"
    SMALL = "小额"


class CaseStage(enum.Enum):
    FILING = "立案"
    FIRST_INSTANCE = "一审"
    SECOND_INSTANCE = "二审"
    RETRIAL = "再审"
    EXECUTION = "执行"
    CLOSED = "已结案"


class UserRole(enum.Enum):
    DEPT_HEAD = "部门负责人"
    HANDLER = "承办人"
    MANAGEMENT = "管理层"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String(50), unique=True, index=True, nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=False)
    full_name = Column(String(100), nullable=False)
    role = Column(String(20), nullable=False)
    department = Column(String(100))
    phone = Column(String(20))
    wechat = Column(String(50))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    cases = relationship("Case", back_populates="handler")
    reminders = relationship("Reminder", back_populates="user")
    notifications = relationship("Notification", back_populates="user")


class Case(Base):
    __tablename__ = "cases"

    id = Column(Integer, primary_key=True, index=True)
    case_number = Column(String(100), unique=True, index=True, nullable=False)
    case_name = Column(String(200), nullable=False)
    case_type = Column(String(20), nullable=False)
    risk_level = Column(String(20), nullable=False)
    stage = Column(String(20), nullable=False)
    
    handler_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    handler = relationship("User", back_populates="cases")
    handlers = Column(String(200))
    
    subject_amount = Column(Numeric(15, 2), default=0)
    claim_amount = Column(Numeric(15, 2), default=0)
    recovery_amount = Column(Numeric(15, 2), default=0)
    
    court_name = Column(String(200))
    case_number_court = Column(String(100))
    
    plaintiff = Column(Text)
    defendant = Column(Text)
    third_party = Column(Text)
    
    filing_date = Column(Date)
    first_instance_date = Column(Date)
    second_instance_date = Column(Date)
    retrial_date = Column(Date)
    execution_date = Column(Date)
    closed_date = Column(Date)
    
    evidence_deadline = Column(Date)
    appeal_deadline = Column(Date)
    retrial_deadline = Column(Date)
    execution_deadline = Column(Date)
    
    lawyer_name = Column(String(100))
    lawyer_firm = Column(String(200))
    lawyer_fee = Column(Numeric(15, 2), default=0)
    
    property_preservation = Column(Text)
    
    summary = Column(Text)
    current_status = Column(Text)
    next_action = Column(Text)
    
    is_manual_major = Column(Boolean, default=False)
    is_active = Column(Boolean, default=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    progress_records = relationship("CaseProgress", back_populates="case", cascade="all, delete-orphan")
    reminders = relationship("Reminder", back_populates="case", cascade="all, delete-orphan")
    documents = relationship("Document", back_populates="case", cascade="all, delete-orphan")
    expenses = relationship("Expense", back_populates="case", cascade="all, delete-orphan")


class CaseProgress(Base):
    __tablename__ = "case_progress"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("cases.id"), nullable=False)
    case = relationship("Case", back_populates="progress_records")
    
    progress_date = Column(Date, nullable=False)
    stage = Column(String(20))
    content = Column(Text, nullable=False)
    previous_content = Column(Text)
    
    mentioned_users = Column(Text)
    
    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Reminder(Base):
    __tablename__ = "reminders"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("cases.id"), nullable=False)
    case = relationship("Case", back_populates="reminders")
    
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    user = relationship("User", back_populates="reminders")
    
    reminder_type = Column(String(50), nullable=False)
    deadline = Column(Date, nullable=False)
    
    remind_7_days = Column(Boolean, default=False)
    remind_3_days = Column(Boolean, default=False)
    remind_1_day = Column(Boolean, default=False)
    
    email_sent = Column(Boolean, default=False)
    wechat_sent = Column(Boolean, default=False)
    enterprise_wechat_sent = Column(Boolean, default=False)
    
    is_active = Column(Boolean, default=True)
    is_completed = Column(Boolean, default=False)
    completed_at = Column(DateTime, nullable=True)
    reminder_count = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    user = relationship("User", back_populates="notifications")
    
    title = Column(String(200), nullable=False)
    content = Column(Text, nullable=False)
    notification_type = Column(String(50), nullable=False)
    
    is_read = Column(Boolean, default=False)
    read_at = Column(DateTime)
    
    created_at = Column(DateTime, default=datetime.utcnow)


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("cases.id"), nullable=False)
    case = relationship("Case", back_populates="documents")
    
    document_name = Column(String(200), nullable=False)
    document_type = Column(String(50), nullable=False)
    document_category = Column(String(50), default="其他")
    file_path = Column(String(500), nullable=False)
    file_size = Column(Integer)
    file_extension = Column(String(20))
    
    version = Column(Integer, default=1)
    description = Column(Text)
    
    # AI解析相关字段
    ai_parsed = Column(Boolean, default=False)
    ai_parse_status = Column(String(20), default="pending")  # pending, processing, completed, failed
    ai_parse_result = Column(Text)
    ai_error_message = Column(Text)
    
    uploaded_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Expense(Base):
    __tablename__ = "expenses"

    id = Column(Integer, primary_key=True, index=True)
    case_id = Column(Integer, ForeignKey("cases.id"), nullable=False)
    case = relationship("Case", back_populates="expenses")
    
    expense_type = Column(String(50), nullable=False)
    amount = Column(Numeric(15, 2), nullable=False)
    payment_date = Column(Date)
    payee = Column(String(200))
    
    description = Column(Text)
    invoice_number = Column(String(100))
    
    budget_amount = Column(Numeric(15, 2))
    is_over_budget = Column(Boolean, default=False)

    created_by = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Handler(Base):
    __tablename__ = "handlers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), unique=True, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class CourtReminder(Base):
    __tablename__ = "court_reminders"

    id = Column(Integer, primary_key=True, index=True)
    court_date = Column(Date, nullable=False)
    court_name = Column(String(200))
    handler_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    handler = relationship("User")
    court_time = Column(String(20))
    subject_amount = Column(Numeric(15, 2), default=0)
    case_name = Column(String(300))
    plaintiff = Column(String(200))
    defendant = Column(String(200))
    case_id = Column(Integer)
    hearing_status = Column(String(20))
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)

    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    user = relationship("User")

    action = Column(String(20), nullable=False)
    entity_type = Column(String(50), nullable=False)
    entity_id = Column(Integer, nullable=False)

    case_id = Column(Integer, ForeignKey("cases.id"))
    case = relationship("Case")

    case_number = Column(String(100))
    case_name = Column(String(200))

    field_name = Column(String(100))
    old_value = Column(Text)
    new_value = Column(Text)

    description = Column(Text)

    ip_address = Column(String(50))
    user_agent = Column(String(500))

    created_at = Column(DateTime, default=datetime.utcnow)
