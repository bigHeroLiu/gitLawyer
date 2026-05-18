from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status, Query
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import User
from app.schemas.schemas import CaseCreate, CaseUpdate, CaseResponse, CaseProgressCreate, CaseProgressResponse
from app.services.case_service import CaseService
import csv
import io

router = APIRouter()


class BatchDeleteRequest(BaseModel):
    case_ids: List[int]


@router.post("/")
def create_case(
    case_create: CaseCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    import logging
    logger = logging.getLogger(__name__)
    
    try:
        logger.info(f"创建案件请求 - 用户: {current_user.username}, 数据: {case_create.dict()}")
        case, is_new = CaseService.create_case(db, case_create, current_user.id)
        if is_new:
            logger.info(f"案件创建成功 - ID: {case.id}, 案号: {case.case_number}")
        else:
            logger.info(f"案件已存在 - ID: {case.id}, 案号: {case.case_number}")
        return {"case": CaseResponse.from_orm(case), "is_new": is_new}
    except Exception as e:
        logger.error(f"创建案件失败 - 错误: {str(e)}", exc_info=True)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"创建案件失败: {str(e)}"
        )


@router.get("/", response_model=dict)
def get_cases(
    case_type: Optional[str] = None,
    risk_level: Optional[str] = None,
    stage: Optional[str] = None,
    keyword: Optional[str] = None,
    handler: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(100, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    cases, total = CaseService.get_cases(
        db, current_user, case_type, risk_level, stage, keyword, handler, skip, limit
    )
    return {
        "cases": [CaseResponse.from_orm(c) for c in cases],
        "total": total,
        "skip": skip,
        "limit": limit
    }


@router.get("/export")
def export_cases(
    case_type: Optional[str] = None,
    risk_level: Optional[str] = None,
    stage: Optional[str] = None,
    keyword: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    cases, _ = CaseService.get_cases(
        db, current_user, case_type, risk_level, stage, keyword, 0, 10000
    )
    
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow([
        '案号', '案件名称', '案件类型', '风险等级', '案件阶段',
        '标的金额', '诉请金额', '原告', '被告', '第三人',
        '法院名称', '案号', '律师', '律所', '摘要'
    ])
    
    for case in cases:
        writer.writerow([
            case.case_number or '',
            case.case_name or '',
            case.case_type or '',
            case.risk_level or '',
            case.stage or '',
            float(case.subject_amount) if case.subject_amount else 0,
            float(case.claim_amount) if case.claim_amount else 0,
            case.plaintiff or '',
            case.defendant or '',
            case.third_party or '',
            case.court_name or '',
            case.case_number_court or '',
            case.lawyer_name or '',
            case.lawyer_firm or '',
            case.summary or '',
        ])
    
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=cases_export.csv"}
    )


@router.get("/{case_id}", response_model=CaseResponse)
def get_case(
    case_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    case = CaseService.get_case_by_id(db, case_id, current_user)
    if not case:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="案件不存在或无权限访问"
        )
    return CaseResponse.from_orm(case)


@router.put("/{case_id}", response_model=CaseResponse)
def update_case(
    case_id: int,
    case_update: CaseUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    case = CaseService.update_case(db, case_id, case_update, current_user)
    if not case:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="案件不存在或无权限修改"
        )
    return CaseResponse.from_orm(case)


@router.delete("/{case_id}")
def delete_case(
    case_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    if not CaseService.delete_case(db, case_id, current_user):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="案件不存在或无权限删除"
        )
    return {"message": "案件已删除"}


@router.delete("/batch/delete")
def batch_delete_cases(
    request: BatchDeleteRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    success, deleted_count = CaseService.delete_cases(db, request.case_ids, current_user)
    if not success:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权限执行批量删除操作"
        )
    return {"message": f"成功删除 {deleted_count} 个案件"}


@router.post("/{case_id}/progress", response_model=CaseProgressResponse)
def add_case_progress(
    case_id: int,
    progress_create: CaseProgressCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    progress = CaseService.add_progress(
        db, case_id, progress_create.dict(), current_user.id
    )
    if not progress:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="案件不存在"
        )
    return progress


@router.get("/{case_id}/progress", response_model=list[CaseProgressResponse])
def get_case_progress(
    case_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    case = CaseService.get_case_by_id(db, case_id, current_user)
    if not case:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="案件不存在或无权限访问"
        )
    return CaseService.get_case_progress(db, case_id)
