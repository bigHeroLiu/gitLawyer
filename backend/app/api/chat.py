import httpx
import json
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import func
from pydantic import BaseModel
from typing import Optional
from app.core.database import get_db
from app.models.models import User, Case, Reminder
from app.core.security import get_current_user, get_default_user

router = APIRouter()

OLLAMA_BASE_URL = "http://10.163.252.75:11434"
OLLAMA_MODEL = "gemma4:26b"


class ChatRequest(BaseModel):
    message: str
    context: Optional[dict] = None


class ChatResponse(BaseModel):
    response: str
    data: Optional[dict] = None


def get_case_summary() -> str:
    return """
当前案件台账摘要：
- 案件总数
- 在办案件数量
- 已结案件数量
- 案件类型分布（诉讼-经销商、诉讼-非经销商、诉讼-劳动、仲裁、执行）
- 案件阶段分布（立案、一审、二审、执行、已结案）
- 风险等级分布（重大、普通、小额）
- 待办提醒数量
"""


def query_database(message: str, db: Session) -> dict:
    message_lower = message.lower()
    result = {}
    
    if "案件" in message and ("总数" in message or "多少" in message or "数量" in message or "概览" in message or "摘要" in message):
        total = db.query(Case).filter(Case.is_active == True).count()
        active = db.query(Case).filter(Case.is_active == True, Case.stage != "已结案").count()
        closed = db.query(Case).filter(Case.is_active == True, Case.stage == "已结案").count()
        major = db.query(Case).filter(Case.is_active == True, Case.risk_level == "重大").count()
        
        type_counts = db.query(Case.case_type, func.count(Case.id)).filter(Case.is_active == True).group_by(Case.case_type).all()
        stage_counts = db.query(Case.stage, func.count(Case.id)).filter(Case.is_active == True).group_by(Case.stage).all()
        
        result = {
            "total_cases": total,
            "active_cases": active,
            "closed_cases": closed,
            "major_cases": major,
            "by_type": {t[0]: t[1] for t in type_counts if t[0]},
            "by_stage": {s[0]: s[1] for s in stage_counts if s[0]},
        }
    
    elif "统计" in message or "分析" in message:
        total = db.query(Case).filter(Case.is_active == True).count()
        active = db.query(Case).filter(Case.is_active == True, Case.stage != "已结案").count()
        closed = db.query(Case).filter(Case.is_active == True, Case.stage == "已结案").count()
        major = db.query(Case).filter(Case.is_active == True, Case.risk_level == "重大").count()
        
        type_counts = db.query(Case.case_type, func.count(Case.id)).filter(Case.is_active == True).group_by(Case.case_type).all()
        stage_counts = db.query(Case.stage, func.count(Case.id)).filter(Case.is_active == True).group_by(Case.stage).all()
        
        result = {
            "total_cases": total,
            "active_cases": active,
            "closed_cases": closed,
            "major_cases": major,
            "by_type": {t[0]: t[1] for t in type_counts if t[0]},
            "by_stage": {s[0]: s[1] for s in stage_counts if s[0]},
        }
    
    elif "在办" in message or "进行中" in message:
        cases = db.query(Case).filter(Case.is_active == True, Case.stage != "已结案").limit(20).all()
        result = {
            "cases": [
                {
                    "id": c.id,
                    "case_number": c.case_number,
                    "case_name": c.case_name,
                    "case_type": c.case_type,
                    "stage": c.stage,
                    "risk_level": c.risk_level,
                    "subject_amount": float(c.subject_amount) if c.subject_amount else 0,
                }
                for c in cases
            ]
        }
    
    elif "结案" in message or "已结" in message:
        cases = db.query(Case).filter(Case.is_active == True, Case.stage == "已结案").limit(20).all()
        result = {
            "cases": [
                {
                    "id": c.id,
                    "case_number": c.case_number,
                    "case_name": c.case_name,
                    "subject_amount": float(c.subject_amount) if c.subject_amount else 0,
                }
                for c in cases
            ]
        }
    
    elif "标的" in message:
        total = db.query(func.sum(Case.subject_amount)).filter(Case.is_active == True).scalar() or 0
        claim = db.query(func.sum(Case.claim_amount)).filter(Case.is_active == True).scalar() or 0
        recovery = db.query(func.sum(Case.recovery_amount)).filter(Case.is_active == True).scalar() or 0
        result = {
            "total_subject_amount": float(total),
            "total_claim_amount": float(claim),
            "total_recovery_amount": float(recovery),
            "recovery_rate": round(float(recovery) / float(claim) * 100, 2) if claim > 0 else 0,
        }
    
    elif "类型" in message or "分布" in message:
        type_counts = db.query(Case.case_type, func.count(Case.id)).filter(
            Case.is_active == True, Case.case_type.isnot(None), Case.case_type != ''
        ).group_by(Case.case_type).all()
        result = {"by_type": {t[0]: t[1] for t in type_counts}}
    
    elif "阶段" in message:
        stage_counts = db.query(Case.stage, func.count(Case.id)).filter(
            Case.is_active == True, Case.stage.isnot(None), Case.stage != ''
        ).group_by(Case.stage).all()
        result = {"by_stage": {s[0]: s[1] for s in stage_counts}}
    
    elif "风险" in message or "重大" in message:
        major = db.query(Case).filter(Case.is_active == True, Case.risk_level == "重大").limit(20).all()
        result = {
            "major_cases": [
                {
                    "id": c.id,
                    "case_number": c.case_number,
                    "case_name": c.case_name,
                    "subject_amount": float(c.subject_amount) if c.subject_amount else 0,
                }
                for c in major
            ]
        }
    
    elif "提醒" in message or "待办" in message:
        reminders = db.query(Reminder).filter(
            Reminder.user_id == 1, Reminder.is_active == True
        ).limit(20).all()
        if reminders:
            case_ids = list(set([r.case_id for r in reminders]))
            cases = db.query(Case).filter(Case.id.in_(case_ids)).all()
            case_map = {c.id: {"case_number": c.case_number, "case_name": c.case_name} for c in cases}
            result = {
                "reminders": [
                    {
                        "id": r.id,
                        "case_number": case_map.get(r.case_id, {}).get("case_number"),
                        "case_name": case_map.get(r.case_id, {}).get("case_name"),
                        "type": r.reminder_type,
                        "deadline": r.deadline,
                    }
                    for r in reminders
                ]
            }
    
    elif "劳动" in message:
        cases = db.query(Case).filter(Case.is_active == True, Case.case_type == "诉讼-劳动").limit(20).all()
        result = {
            "cases": [
                {
                    "id": c.id,
                    "case_number": c.case_number,
                    "case_name": c.case_name,
                    "stage": c.stage,
                    "subject_amount": float(c.subject_amount) if c.subject_amount else 0,
                }
                for c in cases
            ]
        }
    
    elif "经销商" in message:
        cases = db.query(Case).filter(Case.is_active == True, Case.case_type == "诉讼-经销商").limit(20).all()
        result = {
            "cases": [
                {
                    "id": c.id,
                    "case_number": c.case_number,
                    "case_name": c.case_name,
                    "stage": c.stage,
                    "subject_amount": float(c.subject_amount) if c.subject_amount else 0,
                }
                for c in cases
            ]
        }
    
    elif "仲裁" in message:
        cases = db.query(Case).filter(Case.is_active == True, Case.case_type == "仲裁").limit(20).all()
        result = {
            "cases": [
                {
                    "id": c.id,
                    "case_number": c.case_number,
                    "case_name": c.case_name,
                    "stage": c.stage,
                    "subject_amount": float(c.subject_amount) if c.subject_amount else 0,
                }
                for c in cases
            ]
        }
    
    elif "搜索" in message or "查询" in message:
        keyword = message.replace("搜索", "").replace("查询", "").strip()
        if keyword and len(keyword) > 1:
            cases = db.query(Case).filter(
                Case.is_active == True,
                (Case.case_name.contains(keyword)) | (Case.case_number.contains(keyword))
            ).limit(20).all()
            result = {
                "keyword": keyword,
                "cases": [
                    {
                        "id": c.id,
                        "case_number": c.case_number,
                        "case_name": c.case_name,
                        "case_type": c.case_type,
                    }
                    for c in cases
                ]
            }
    
    elif "案件" in message:
        cases = db.query(Case).filter(Case.is_active == True).limit(50).all()
        result = {
            "cases": [
                {
                    "id": c.id,
                    "case_number": c.case_number,
                    "case_name": c.case_name,
                    "case_type": c.case_type,
                    "stage": c.stage,
                    "risk_level": c.risk_level,
                    "subject_amount": float(c.subject_amount) if c.subject_amount else 0,
                }
                for c in cases
            ]
        }
    
    return result


def call_gemma(prompt: str) -> str:
    try:
        system_prompt = """你是一个专业的法务台账管理系统AI助手。请根据数据库查询结果，用友好的中文回答用户的问题。

你可以查询和分析以下信息：
- 案件总数、在办案件、已结案件
- 案件标的总额、诉请金额，回款金额
- 案件类型分布（诉讼-经销商、诉讼-非经销商、诉讼-劳动、仲裁、执行）
- 案件阶段分布（立案、一审、二审、执行、已结案）
- 风险等级分布（重大，普通、小额）
- 重大案件列表
- 特定类型案件（劳动争议、经销商纠纷、仲裁案件）
- 待办提醒
- 按关键词搜索案件

请用简洁、专业的语言回答。不要使用**加粗**或其他markdown格式。如果数据库没有相关信息，请明确告知用户。"""

        with httpx.Client(timeout=httpx.Timeout(300.0, connect=30.0)) as client:
            response = client.post(
                f"{OLLAMA_BASE_URL}/api/chat",
                json={
                    "model": OLLAMA_MODEL,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.3,
                    "max_tokens": 1000,
                    "stream": False
                }
            )
            
            if response.status_code == 200:
                try:
                    result = response.json()
                    content = result.get("message", {}).get("content", "")
                    return content if content else "AI未返回有效回答"
                except Exception as e:
                    return f"解析AI响应失败: {str(e)}\n原始响应: {response.text[:200]}"
            elif response.status_code == 502:
                return "AI服务暂时不可用，请稍后重试。"
            else:
                return f"AI服务响应错误: {response.status_code}\n{response.text[:200]}"
    except httpx.ConnectError:
        return "无法连接到AI服务，请检查Ollama服务是否运行。"
    except httpx.TimeoutException:
        return "AI服务响应超时，请稍后重试。"
    except Exception as e:
        return f"AI服务调用失败: {str(e)}"


def call_gemma_stream(prompt: str):
    try:
        system_prompt = """你是一个专业的法务台账管理系统AI助手。请根据数据库查询结果，用友好的中文回答用户的问题。

你可以查询和分析以下信息：
- 案件总数、在办案件、已结案件
- 案件标的总额、诉请金额，回款金额
- 案件类型分布（诉讼-经销商、诉讼-非经销商、诉讼-劳动、仲裁、执行）
- 案件阶段分布（立案、一审、二审、执行、已结案）
- 风险等级分布（重大，普通、小额）
- 重大案件列表
- 特定类型案件（劳动争议、经销商纠纷、仲裁案件）
- 待办提醒
- 按关键词搜索案件

请用简洁、专业的语言回答。不要使用**加粗**或其他markdown格式。如果数据库没有相关信息，请明确告知用户。"""

        with httpx.Client(timeout=httpx.Timeout(300.0, connect=30.0)) as client:
            with client.stream(
                "POST",
                f"{OLLAMA_BASE_URL}/api/chat",
                json={
                    "model": OLLAMA_MODEL,
                    "messages": [
                        {"role": "system", "content": system_prompt},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.3,
                    "max_tokens": 1000,
                    "stream": True
                }
            ) as response:
                if response.status_code == 200:
                    for line in response.iter_lines():
                        if line:
                            try:
                                data = json.loads(line)
                                content = data.get("message", {}).get("content", "")
                                if content:
                                    yield content
                            except json.JSONDecodeError:
                                continue
                elif response.status_code == 502:
                    yield "AI服务暂时不可用，请稍后重试。"
                else:
                    yield f"AI服务响应错误: {response.status_code}"
    except httpx.ConnectError:
        yield "无法连接到AI服务，请检查Ollama服务是否运行。"
    except httpx.TimeoutException:
        yield "AI服务响应超时，请稍后重试。"
    except Exception as e:
        yield f"AI服务调用失败: {str(e)}"


@router.post("/stream")
def chat_stream(
    request: ChatRequest,
    current_user: User = Depends(get_default_user),
    db: Session = Depends(get_db)
):
    user_message = request.message.strip()
    
    db_data = query_database(user_message, db)
    
    if db_data:
        data_summary = f"数据库查询结果：\n{db_data}\n\n用户问题：{user_message}"
    else:
        data_summary = f"数据库无相关数据。用户问题：{user_message}"
    
    return StreamingResponse(
        call_gemma_stream(data_summary),
        media_type="text/plain",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        }
    )


@router.post("/", response_model=ChatResponse)
def chat(
    request: ChatRequest,
    current_user: User = Depends(get_default_user),
    db: Session = Depends(get_db)
):
    user_message = request.message.strip()
    
    db_data = query_database(user_message, db)
    
    if db_data:
        data_summary = f"数据库查询结果：\n{db_data}\n\n用户问题：{user_message}"
    else:
        data_summary = f"数据库无相关数据。用户问题：{user_message}"
    
    ai_response = call_gemma(data_summary)
    
    return ChatResponse(response=ai_response, data=db_data)
