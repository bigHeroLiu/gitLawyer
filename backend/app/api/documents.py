import os
import shutil
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.config import settings
from app.models.models import User, Document, Case
from app.services.ai_parser import extract_text_from_file, parse_document_simple, parse_excel_rows_to_cases, get_document_type
from app.services.audit_service import AuditService
from app.core.security import get_default_user
from pydantic import BaseModel

router = APIRouter()

UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "uploads")
os.makedirs(UPLOAD_DIR, exist_ok=True)


class DocumentResponse(BaseModel):
    id: int
    case_id: int
    document_name: str
    document_type: str
    document_category: Optional[str] = None
    file_path: str
    file_size: Optional[int] = None
    file_extension: Optional[str] = None
    version: int
    description: Optional[str] = None
    ai_parsed: bool
    ai_parse_status: str
    ai_parse_result: Optional[str] = None
    ai_error_message: Optional[str] = None
    uploaded_by: Optional[int] = None
    created_at: str
    updated_at: str

    class Config:
        from_attributes = True


@router.post("/upload")
async def upload_document(
    case_id: Optional[int] = Form(None),
    description: Optional[str] = Form(None),
    document_category: Optional[str] = Form("其他"),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_default_user)
):
    if case_id and case_id > 0:
        case = db.query(Case).filter(Case.id == case_id).first()
        if not case:
            raise HTTPException(status_code=404, detail="案件不存在")
        case_upload_dir = os.path.join(UPLOAD_DIR, str(case_id))
    else:
        case_id = 0
        case_upload_dir = os.path.join(UPLOAD_DIR, "temp")
    
    os.makedirs(case_upload_dir, exist_ok=True)
    
    file_extension = os.path.splitext(file.filename)[1].lower()
    unique_filename = f"{int(os.times().elapsed * 1000)}_{file.filename}"
    file_path = os.path.join(case_upload_dir, unique_filename)
    
    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)
    
    file_size = os.path.getsize(file_path)
    doc_type = get_document_type(file.filename)
    
    document = Document(
        case_id=case_id,
        document_name=file.filename,
        document_type=doc_type,
        document_category=document_category,
        file_path=file_path,
        file_size=file_size,
        file_extension=file_extension,
        description=description,
        uploaded_by=current_user.id,
        ai_parse_status="pending"
    )
    
    db.add(document)
    db.commit()
    db.refresh(document)
    
    if case_id and case_id > 0:
        case = db.query(Case).filter(Case.id == case_id).first()
        AuditService.log(
            db=db,
            user_id=current_user.id,
            action="UPLOAD",
            entity_type="document",
            entity_id=document.id,
            case_id=case_id,
            case_number=case.case_number if case else "",
            case_name=case.case_name if case else "",
            description=f"上传附件: {file.filename}",
        )
    
    return {
        "id": document.id,
        "document_name": document.document_name,
        "document_type": document.document_type,
        "file_size": document.file_size,
        "message": "文件上传成功"
    }


@router.post("/{document_id}/parse")
async def parse_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_default_user)
):
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="文档不存在")
    
    document.ai_parse_status = "processing"
    db.commit()
    
    try:
        if document.document_type == "excel":
            parsed_cases = parse_excel_rows_to_cases(document.file_path, document.file_extension or "")
            if not parsed_cases:
                document.ai_parse_status = "failed"
                document.ai_error_message = "无法解析Excel数据"
                db.commit()
                AuditService.log(
                    db=db,
                    user_id=current_user.id,
                    action="PARSE",
                    entity_type="document",
                    entity_id=document.id,
                    case_id=document.case_id,
                    description=f"解析附件失败: {document.document_name}",
                )
                return {"status": "failed", "message": "无法解析Excel数据"}
            document.ai_parsed = True
            document.ai_parse_status = "completed"
            document.ai_parse_result = str({"parsed_cases_count": len(parsed_cases), "cases": parsed_cases})
            db.commit()
            db.refresh(document)
            AuditService.log(
                db=db,
                user_id=current_user.id,
                action="PARSE",
                entity_type="document",
                entity_id=document.id,
                case_id=document.case_id,
                description=f"解析Excel附件成功: {document.document_name}，共 {len(parsed_cases)} 条数据",
            )
            return {
                "status": "completed",
                "result": {"parsed_cases_count": len(parsed_cases), "cases": parsed_cases},
                "message": f"成功解析 {len(parsed_cases)} 条案件数据"
            }

        text_content = extract_text_from_file(document.file_path, document.file_extension or "")

        if not text_content or "失败" in text_content:
            document.ai_parse_status = "failed"
            document.ai_error_message = text_content or "无法提取文件内容"
            db.commit()
            AuditService.log(
                db=db,
                user_id=current_user.id,
                action="PARSE",
                entity_type="document",
                entity_id=document.id,
                case_id=document.case_id,
                description=f"解析附件失败: {document.document_name}",
            )
            return {"status": "failed", "message": document.ai_error_message}

        parse_result = parse_document_simple(text_content, document.document_name)

        if parse_result.get("success"):
            document.ai_parsed = True
            document.ai_parse_status = "completed"
            document.ai_parse_result = str(parse_result.get("result", {}))
            AuditService.log(
                db=db,
                user_id=current_user.id,
                action="PARSE",
                entity_type="document",
                entity_id=document.id,
                case_id=document.case_id,
                description=f"解析附件成功: {document.document_name}",
            )
        else:
            document.ai_parse_status = "failed"
            document.ai_error_message = parse_result.get("error", "解析失败")
            AuditService.log(
                db=db,
                user_id=current_user.id,
                action="PARSE",
                entity_type="document",
                entity_id=document.id,
                case_id=document.case_id,
                description=f"解析附件失败: {document.document_name}",
            )

        db.commit()
        db.refresh(document)

        return {
            "status": document.ai_parse_status,
            "result": parse_result.get("result"),
            "message": "解析成功" if document.ai_parse_status == "completed" else document.ai_error_message
        }
        
    except Exception as e:
        document.ai_parse_status = "failed"
        document.ai_error_message = str(e)
        db.commit()
        return {"status": "failed", "message": str(e)}


@router.post("/{document_id}/parse-excel")
async def parse_excel_to_cases(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_default_user)
):
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="文档不存在")
    
    if document.document_type not in ["excel"]:
        return {"status": "failed", "message": "仅支持Excel文件批量创建案件"}
    
    document.ai_parse_status = "processing"
    db.commit()
    
    try:
        parsed_cases = parse_excel_rows_to_cases(document.file_path, document.file_extension or "")
        
        if not parsed_cases:
            document.ai_parse_status = "failed"
            document.ai_error_message = "无法解析Excel数据"
            db.commit()
            AuditService.log(
                db=db,
                user_id=current_user.id,
                action="PARSE",
                entity_type="document",
                entity_id=document.id,
                case_id=document.case_id,
                description=f"解析Excel附件失败: {document.document_name}",
            )
            return {"status": "failed", "message": "无法解析Excel数据", "cases": []}
        
        document.ai_parsed = True
        document.ai_parse_status = "completed"
        document.ai_parse_result = str({"parsed_cases_count": len(parsed_cases)})
        db.commit()
        
        AuditService.log(
            db=db,
            user_id=current_user.id,
            action="PARSE",
            entity_type="document",
            entity_id=document.id,
            case_id=document.case_id,
            description=f"解析Excel附件成功: {document.document_name}，共 {len(parsed_cases)} 条数据",
        )
        
        return {
            "status": "completed",
            "cases": parsed_cases,
            "message": f"成功解析 {len(parsed_cases)} 条案件数据"
        }
        
    except Exception as e:
        document.ai_parse_status = "failed"
        document.ai_error_message = str(e)
        db.commit()
        return {"status": "failed", "message": str(e), "cases": []}


@router.get("/case/{case_id}", response_model=List[DocumentResponse])
def get_case_documents(
    case_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_default_user)
):
    documents = db.query(Document).filter(Document.case_id == case_id).all()
    
    result = []
    for doc in documents:
        result.append(DocumentResponse(
            id=doc.id,
            case_id=doc.case_id,
            document_name=doc.document_name,
            document_type=doc.document_type,
            document_category=doc.document_category,
            file_path=doc.file_path,
            file_size=doc.file_size,
            file_extension=doc.file_extension,
            version=doc.version,
            description=doc.description,
            ai_parsed=doc.ai_parsed,
            ai_parse_status=doc.ai_parse_status,
            ai_parse_result=doc.ai_parse_result,
            ai_error_message=doc.ai_error_message,
            uploaded_by=doc.uploaded_by,
            created_at=doc.created_at.isoformat() if doc.created_at else "",
            updated_at=doc.updated_at.isoformat() if doc.updated_at else ""
        ))
    
    return result


@router.delete("/{document_id}")
def delete_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_default_user)
):
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="文档不存在")
    
    if os.path.exists(document.file_path):
        os.remove(document.file_path)
    
    AuditService.log(
        db=db,
        user_id=current_user.id,
        action="DELETE",
        entity_type="document",
        entity_id=document.id,
        case_id=document.case_id,
        description=f"删除附件: {document.document_name}",
    )
    
    db.delete(document)
    db.commit()
    
    return {"message": "文档已删除"}


@router.get("/{document_id}/download")
def download_document(
    document_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_default_user)
):
    document = db.query(Document).filter(Document.id == document_id).first()
    if not document:
        raise HTTPException(status_code=404, detail="文档不存在")
    
    if not os.path.exists(document.file_path):
        raise HTTPException(status_code=404, detail="文件不存在")
    
    media_type_map = {
        '.pdf': 'application/pdf',
        '.jpg': 'image/jpeg',
        '.jpeg': 'image/jpeg',
        '.png': 'image/png',
        '.gif': 'image/gif',
        '.bmp': 'image/bmp',
        '.webp': 'image/webp',
        '.txt': 'text/plain',
        '.doc': 'application/msword',
        '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        '.xls': 'application/vnd.ms-excel',
        '.xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
    }
    
    ext = document.file_extension or ''
    media_type = media_type_map.get(ext.lower(), 'application/octet-stream')
    
    return FileResponse(
        path=document.file_path,
        filename=document.document_name,
        media_type=media_type,
        headers={'Content-Disposition': f'inline; filename="{document.document_name}"'},
    )
