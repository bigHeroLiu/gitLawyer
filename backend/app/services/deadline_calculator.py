from datetime import date, timedelta
from typing import Optional
from app.models.models import Case
from dateutil import parser


class DeadlineCalculator:
    
    @staticmethod
    def parse_date(date_value) -> Optional[date]:
        if date_value is None:
            return None
        if isinstance(date_value, date):
            return date_value
        if isinstance(date_value, str):
            try:
                return parser.parse(date_value).date()
            except:
                return None
        return None
    
    @staticmethod
    def calculate_evidence_deadline(filing_date: date, is_civil: bool = True) -> date:
        if is_civil:
            return filing_date + timedelta(days=15)
        else:
            return filing_date + timedelta(days=30)
    
    @staticmethod
    def calculate_appeal_deadline(judgment_date: date, is_civil: bool = True) -> date:
        if is_civil:
            return judgment_date + timedelta(days=15)
        else:
            return judgment_date + timedelta(days=10)
    
    @staticmethod
    def calculate_retrial_deadline(judgment_date: date) -> date:
        return judgment_date + timedelta(days=180)
    
    @staticmethod
    def calculate_execution_deadline(judgment_date: date) -> date:
        return judgment_date + timedelta(days=730)
    
    @staticmethod
    def calculate_case_deadlines(case: Case) -> dict:
        deadlines = {}
        
        filing_date = DeadlineCalculator.parse_date(case.filing_date)
        if filing_date and not case.evidence_deadline:
            is_civil = case.case_type not in ["诉讼-劳动", "仲裁"]
            deadlines['evidence_deadline'] = DeadlineCalculator.calculate_evidence_deadline(
                filing_date, is_civil
            )
        
        first_instance_date = DeadlineCalculator.parse_date(case.first_instance_date)
        if first_instance_date and not case.appeal_deadline:
            is_civil = case.case_type not in ["诉讼-劳动", "仲裁"]
            deadlines['appeal_deadline'] = DeadlineCalculator.calculate_appeal_deadline(
                first_instance_date, is_civil
            )
        
        second_instance_date = DeadlineCalculator.parse_date(case.second_instance_date)
        if second_instance_date and not case.retrial_deadline:
            deadlines['retrial_deadline'] = DeadlineCalculator.calculate_retrial_deadline(
                second_instance_date
            )
        
        if first_instance_date and case.stage == "一审" and not case.execution_deadline:
            deadlines['execution_deadline'] = DeadlineCalculator.calculate_execution_deadline(
                first_instance_date
            )
        
        return deadlines
    
    @staticmethod
    def get_deadline_status(deadline: date) -> dict:
        today = date.today()
        days_remaining = (deadline - today).days
        
        if days_remaining < 0:
            return {
                "status": "overdue",
                "days_remaining": days_remaining,
                "message": f"已逾期{abs(days_remaining)}天"
            }
        elif days_remaining == 0:
            return {
                "status": "today",
                "days_remaining": 0,
                "message": "今日到期"
            }
        elif days_remaining <= 1:
            return {
                "status": "urgent",
                "days_remaining": days_remaining,
                "message": f"还剩{days_remaining}天"
            }
        elif days_remaining <= 3:
            return {
                "status": "warning",
                "days_remaining": days_remaining,
                "message": f"还剩{days_remaining}天"
            }
        elif days_remaining <= 7:
            return {
                "status": "notice",
                "days_remaining": days_remaining,
                "message": f"还剩{days_remaining}天"
            }
        else:
            return {
                "status": "normal",
                "days_remaining": days_remaining,
                "message": f"还剩{days_remaining}天"
            }
