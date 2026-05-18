from pydantic import BaseModel, EmailStr, field_validator
from datetime import datetime, date
from typing import Optional, List, Union
from decimal import Decimal


def serialize_date(d: Optional[Union[date, str]]) -> Optional[str]:
    if d is None:
        return None
    if isinstance(d, str):
        return d
    if isinstance(d, date):
        return d.isoformat()
    return None


class UserBase(BaseModel):
    username: str
    email: EmailStr
    full_name: str
    role: str
    department: Optional[str] = None
    phone: Optional[str] = None
    wechat: Optional[str] = None


class UserCreate(UserBase):
    password: str


class UserUpdate(BaseModel):
    username: Optional[str] = None
    email: Optional[EmailStr] = None
    full_name: Optional[str] = None
    role: Optional[str] = None
    department: Optional[str] = None
    phone: Optional[str] = None
    wechat: Optional[str] = None


class UserResponse(UserBase):
    id: int
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class CaseBase(BaseModel):
    case_number: str
    case_name: str
    case_type: str
    risk_level: str
    stage: str = "立案"
    subject_amount: Optional[float] = 0
    claim_amount: Optional[float] = 0
    recovery_amount: Optional[float] = 0
    court_name: Optional[str] = None
    case_number_court: Optional[str] = None
    plaintiff: Optional[str] = None
    defendant: Optional[str] = None
    third_party: Optional[str] = None
    filing_date: Optional[Union[date, str]] = None
    closed_date: Optional[Union[date, str]] = None
    lawyer_name: Optional[str] = None
    lawyer_firm: Optional[str] = None
    lawyer_fee: Optional[float] = 0
    property_preservation: Optional[str] = None
    summary: Optional[str] = None
    current_status: Optional[str] = None
    next_action: Optional[str] = None
    handlers: Optional[str] = None
    is_manual_major: Optional[bool] = False

    @field_validator('filing_date', mode='before')
    @classmethod
    def validate_filing_date(cls, v):
        return serialize_date(v)

    @field_validator('closed_date', mode='before')
    @classmethod
    def validate_closed_date(cls, v):
        return serialize_date(v)


class CaseCreate(CaseBase):
    pass


class CaseUpdate(BaseModel):
    case_name: Optional[str] = None
    case_type: Optional[str] = None
    risk_level: Optional[str] = None
    stage: Optional[str] = None
    subject_amount: Optional[float] = None
    claim_amount: Optional[float] = None
    recovery_amount: Optional[float] = None
    court_name: Optional[str] = None
    case_number_court: Optional[str] = None
    plaintiff: Optional[str] = None
    defendant: Optional[str] = None
    third_party: Optional[str] = None
    filing_date: Optional[str] = None
    first_instance_date: Optional[str] = None
    second_instance_date: Optional[str] = None
    retrial_date: Optional[str] = None
    execution_date: Optional[str] = None
    closed_date: Optional[str] = None
    evidence_deadline: Optional[str] = None
    appeal_deadline: Optional[str] = None
    retrial_deadline: Optional[str] = None
    execution_deadline: Optional[str] = None
    lawyer_name: Optional[str] = None
    lawyer_firm: Optional[str] = None
    lawyer_fee: Optional[float] = None
    property_preservation: Optional[str] = None
    summary: Optional[str] = None
    current_status: Optional[str] = None
    next_action: Optional[str] = None
    handlers: Optional[str] = None
    is_manual_major: Optional[bool] = None


class CaseResponse(CaseBase):
    id: int
    handler_id: int
    recovery_amount: Optional[float] = 0
    first_instance_date: Optional[Union[date, str]] = None
    second_instance_date: Optional[Union[date, str]] = None
    retrial_date: Optional[Union[date, str]] = None
    execution_date: Optional[Union[date, str]] = None
    closed_date: Optional[Union[date, str]] = None
    evidence_deadline: Optional[Union[date, str]] = None
    appeal_deadline: Optional[Union[date, str]] = None
    retrial_deadline: Optional[Union[date, str]] = None
    execution_deadline: Optional[Union[date, str]] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime

    @field_validator('first_instance_date', 'second_instance_date', 'retrial_date', 
                      'execution_date', 'closed_date', 'evidence_deadline', 
                      'appeal_deadline', 'retrial_deadline', 'execution_deadline', 
                      'filing_date', mode='before')
    @classmethod
    def validate_dates(cls, v):
        return serialize_date(v)

    class Config:
        from_attributes = True


class CaseProgressBase(BaseModel):
    progress_date: str
    stage: Optional[str] = None
    content: str
    mentioned_users: Optional[str] = None


class CaseProgressCreate(CaseProgressBase):
    pass


class CaseProgressResponse(CaseProgressBase):
    id: int
    case_id: int
    previous_content: Optional[str] = None
    created_by: Optional[int] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ReminderBase(BaseModel):
    reminder_type: str
    deadline: str
    remind_7_days: Optional[bool] = True
    remind_3_days: Optional[bool] = True
    remind_1_day: Optional[bool] = True


class ReminderCreate(ReminderBase):
    case_id: int


class ReminderResponse(ReminderBase):
    id: int
    case_id: int
    case_number: Optional[str] = None
    case_name: Optional[str] = None
    user_id: int
    email_sent: bool
    wechat_sent: bool
    enterprise_wechat_sent: bool
    is_active: bool
    is_completed: bool
    completed_at: Optional[datetime] = None
    reminder_count: int = 0
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    username: Optional[str] = None


class StatisticsResponse(BaseModel):
    total_cases: int = 0
    active_cases: int = 0
    closed_cases: int = 0
    major_cases: int = 0
    total_subject_amount: float = 0
    total_claim_amount: float = 0
    total_recovery_amount: float = 0
    total_expenses: float = 0
    cases_by_type: dict = {}
    cases_by_stage: dict = {}
    cases_by_risk: dict = {}
    lawyer_stats: list = []
    recent_cases: list = []


class ExpenseBase(BaseModel):
    case_id: int
    amount: float
    expense_type: str
    description: Optional[str] = None
    expense_date: Optional[str] = None


class ExpenseCreate(ExpenseBase):
    pass


class ExpenseResponse(ExpenseBase):
    id: int
    user_id: int
    created_at: datetime

    class Config:
        from_attributes = True


class HandlerBase(BaseModel):
    name: str


class HandlerCreate(HandlerBase):
    pass


class HandlerUpdate(BaseModel):
    name: Optional[str] = None


class HandlerResponse(HandlerBase):
    id: int
    is_active: bool
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True
