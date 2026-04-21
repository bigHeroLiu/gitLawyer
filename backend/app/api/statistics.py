from typing import Optional, List
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import func
from datetime import datetime, timedelta
from app.core.database import get_db
from app.models.models import User, Case, Expense, Document
from app.schemas.schemas import StatisticsResponse, ExpenseCreate, ExpenseResponse
from app.core.security import get_default_user
from collections import defaultdict

router = APIRouter()


@router.get("/statistics", response_model=StatisticsResponse)
def get_statistics(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_default_user)
):
    total_cases = db.query(Case).filter(Case.is_active == True).count()
    
    active_cases = db.query(Case).filter(
        Case.is_active == True,
        Case.stage != "已结案"
    ).count()
    
    closed_cases = db.query(Case).filter(
        Case.is_active == True,
        Case.stage == "已结案"
    ).count()
    
    major_cases = db.query(Case).filter(
        Case.is_active == True,
        Case.risk_level == "重大"
    ).count()
    
    subject_amount = db.query(func.sum(Case.subject_amount)).filter(
        Case.is_active == True
    ).scalar() or 0
    
    claim_amount = db.query(func.sum(Case.claim_amount)).filter(
        Case.is_active == True
    ).scalar() or 0
    
    recovery_amount = db.query(func.sum(Case.recovery_amount)).filter(
        Case.is_active == True
    ).scalar() or 0
    
    total_expenses = db.query(func.sum(Expense.amount)).scalar() or 0
    
    cases_by_type = {}
    type_results = db.query(
        Case.case_type,
        func.count(Case.id)
    ).filter(
        Case.is_active == True,
        Case.case_type.isnot(None),
        Case.case_type != ''
    ).group_by(Case.case_type).all()
    for case_type, count in type_results:
        cases_by_type[case_type] = count
    
    cases_by_stage = {}
    stage_results = db.query(
        Case.stage,
        func.count(Case.id)
    ).filter(
        Case.is_active == True,
        Case.stage.isnot(None),
        Case.stage != ''
    ).group_by(Case.stage).all()
    for stage, count in stage_results:
        cases_by_stage[stage] = count
    
    cases_by_risk = {}
    risk_results = db.query(
        Case.risk_level,
        func.count(Case.id)
    ).filter(
        Case.is_active == True,
        Case.risk_level.isnot(None),
        Case.risk_level != ''
    ).group_by(Case.risk_level).all()
    for risk, count in risk_results:
        cases_by_risk[risk] = count
    
    monthly_stats = []
    for i in range(6):
        month_start = datetime.now().replace(day=1) - timedelta(days=i*30)
        month_end = month_start + timedelta(days=30)
        
        month_cases = db.query(func.count(Case.id)).filter(
            Case.is_active == True,
            Case.created_at >= month_start,
            Case.created_at < month_end
        ).scalar() or 0
        
        month_closed = db.query(func.count(Case.id)).filter(
            Case.is_active == True,
            Case.closed_date >= month_start.date(),
            Case.closed_date < month_end.date()
        ).scalar() or 0
        
        month_amount = db.query(func.sum(Case.subject_amount)).filter(
            Case.is_active == True,
            Case.created_at >= month_start,
            Case.created_at < month_end
        ).scalar() or 0
        
        monthly_stats.append({
            "month": month_start.strftime("%Y-%m"),
            "new_cases": month_cases,
            "closed_cases": month_closed,
            "subject_amount": float(month_amount)
        })
    monthly_stats.reverse()
    
    lawyer_stats = []
    lawyer_results = db.query(
        Case.lawyer_name,
        Case.lawyer_firm,
        func.count(Case.id).label("case_count"),
        func.sum(Case.subject_amount).label("total_amount"),
        func.sum(Case.lawyer_fee).label("total_fee")
    ).filter(
        Case.is_active == True,
        Case.lawyer_name.isnot(None)
    ).group_by(Case.lawyer_name, Case.lawyer_firm).all()
    
    for lawyer_name, lawyer_firm, case_count, total_amount, total_fee in lawyer_results:
        lawyer_stats.append({
            "lawyer_name": lawyer_name or "未知",
            "lawyer_firm": lawyer_firm or "未知",
            "case_count": case_count,
            "total_subject_amount": float(total_amount or 0),
            "total_lawyer_fee": float(total_fee or 0)
        })
    
    recent_cases = db.query(Case).filter(
        Case.is_active == True,
        Case.case_number.isnot(None),
        Case.case_number != ''
    ).order_by(Case.created_at.desc()).limit(10).all()
    
    recent_case_list = []
    for case in recent_cases:
        if not case.case_name or case.case_name.strip() == '':
            continue
        recent_case_list.append({
            "id": case.id,
            "case_number": case.case_number,
            "case_name": case.case_name,
            "case_type": case.case_type,
            "risk_level": case.risk_level,
            "stage": case.stage,
            "subject_amount": float(case.subject_amount) if case.subject_amount and case.subject_amount > 0 else None,
            "created_at": case.created_at.strftime("%Y-%m-%d") if case.created_at else ""
        })
    
    recent_case_list = recent_case_list[:10]
    
    return StatisticsResponse(
        total_cases=total_cases,
        active_cases=active_cases,
        closed_cases=closed_cases,
        major_cases=major_cases,
        total_subject_amount=float(subject_amount),
        total_claim_amount=float(claim_amount),
        total_recovery_amount=float(recovery_amount),
        total_expenses=float(total_expenses),
        cases_by_type=cases_by_type,
        cases_by_stage=cases_by_stage,
        cases_by_risk=cases_by_risk,
        monthly_stats=monthly_stats,
        lawyer_stats=lawyer_stats,
        recent_cases=recent_case_list
    )


@router.get("/expenses", response_model=List[ExpenseResponse])
def get_expenses(
    case_id: Optional[int] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_default_user)
):
    query = db.query(Expense)
    if case_id:
        query = query.filter(Expense.case_id == case_id)
    return query.order_by(Expense.created_at.desc()).all()


@router.post("/expenses", response_model=ExpenseResponse)
def create_expense(
    expense: ExpenseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_default_user)
):
    case = db.query(Case).filter(Case.id == expense.case_id).first()
    if not case:
        raise HTTPException(status_code=404, detail="案件不存在")
    
    is_over_budget = False
    if expense.budget_amount and expense.amount > expense.budget_amount:
        is_over_budget = True
    
    db_expense = Expense(
        case_id=expense.case_id,
        expense_type=expense.expense_type,
        amount=expense.amount,
        payment_date=datetime.strptime(expense.payment_date, "%Y-%m-%d").date() if expense.payment_date else None,
        payee=expense.payee,
        description=expense.description,
        invoice_number=expense.invoice_number,
        budget_amount=expense.budget_amount,
        is_over_budget=is_over_budget,
        created_by=current_user.id
    )
    
    db.add(db_expense)
    db.commit()
    db.refresh(db_expense)
    
    return db_expense


@router.get("/expenses/over-budget")
def get_over_budget_expenses(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_default_user)
):
    expenses = db.query(Expense).filter(Expense.is_over_budget == True).all()
    
    result = []
    for expense in expenses:
        case = db.query(Case).filter(Case.id == expense.case_id).first()
        result.append({
            "id": expense.id,
            "case_id": expense.case_id,
            "case_name": case.case_name if case else "未知",
            "case_number": case.case_number if case else "未知",
            "expense_type": expense.expense_type,
            "amount": float(expense.amount),
            "budget_amount": float(expense.budget_amount) if expense.budget_amount else 0,
            "over_amount": float(expense.amount - (expense.budget_amount or 0)),
            "created_at": expense.created_at.strftime("%Y-%m-%d") if expense.created_at else ""
        })
    
    return result


@router.get("/expenses/summary")
def get_expense_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_default_user)
):
    total = db.query(func.sum(Expense.amount)).scalar() or 0
    
    by_type = {}
    type_results = db.query(
        Expense.expense_type,
        func.sum(Expense.amount)
    ).group_by(Expense.expense_type).all()
    for exp_type, amount in type_results:
        by_type[exp_type] = float(amount)
    
    by_case = []
    case_results = db.query(
        Case.id,
        Case.case_number,
        Case.case_name,
        func.sum(Expense.amount).label("total")
    ).join(Expense, Expense.case_id == Case.id).group_by(
        Case.id, Case.case_number, Case.case_name
    ).all()
    
    for case_id, case_number, case_name, total_expense in case_results:
        by_case.append({
            "case_id": case_id,
            "case_number": case_number,
            "case_name": case_name,
            "total": float(total_expense or 0)
        })
    
    return {
        "total": float(total),
        "by_type": by_type,
        "by_case": by_case
    }


from fastapi import HTTPException
