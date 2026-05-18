import httpx
import json
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import func
from pydantic import BaseModel
from typing import Optional
from app.core.database import get_db
from app.models.models import User, Case, Reminder, Document, CaseProgress
from app.core.security import get_current_user, get_default_user

router = APIRouter()

OLLAMA_BASE_URL = "http://10.163.252.75:11434"
OLLAMA_MODEL = "fredrezones55/Qwen3.6-35B-A3B-Uncensored-HauhauCS-Aggressive:latest"


class ChatRequest(BaseModel):
    message: str
    context: Optional[dict] = None


class ChatResponse(BaseModel):
    response: str
    data: Optional[dict] = None


class CaseSummaryRequest(BaseModel):
    case_id: int
    model: Optional[str] = 'local'


class CaseSummaryResponse(BaseModel):
    case_summary: str
    document_list: str
    claim_comparison: str
    legal_risk_analysis: str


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
    
    if "金额" in message and ("合计" in message or "总额" in message or "总计" in message or "汇总" in message or "多少" in message):
        total = db.query(Case).filter(Case.is_active == True).count()
        total_subject = db.query(func.sum(Case.subject_amount)).filter(Case.is_active == True).scalar() or 0
        total_claim = db.query(func.sum(Case.claim_amount)).filter(Case.is_active == True).scalar() or 0
        total_recovery = db.query(func.sum(Case.recovery_amount)).filter(Case.is_active == True).scalar() or 0
        
        type_amounts = db.query(
            Case.case_type,
            func.sum(Case.subject_amount),
            func.count(Case.id)
        ).filter(Case.is_active == True, Case.case_type.isnot(None)).group_by(Case.case_type).all()
        
        result = {
            "total_cases": total,
            "total_subject_amount": float(total_subject),
            "total_claim_amount": float(total_claim),
            "total_recovery_amount": float(total_recovery),
            "recovery_rate": round(float(total_recovery) / float(total_claim) * 100, 2) if total_claim > 0 else 0,
            "by_type": [
                {"type": t[0], "count": t[2], "total_amount": float(t[1] or 0)}
                for t in type_amounts
            ],
        }
    
    elif "案件" in message and ("总数" in message or "多少" in message or "数量" in message or "概览" in message or "摘要" in message):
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
    
    elif "标的" in message or "诉请" in message or "回款" in message:
        total = db.query(Case).filter(Case.is_active == True).count()
        total_subject = db.query(func.sum(Case.subject_amount)).filter(Case.is_active == True).scalar() or 0
        total_claim = db.query(func.sum(Case.claim_amount)).filter(Case.is_active == True).scalar() or 0
        total_recovery = db.query(func.sum(Case.recovery_amount)).filter(Case.is_active == True).scalar() or 0
        result = {
            "total_cases": total,
            "total_subject_amount": float(total_subject),
            "total_claim_amount": float(total_claim),
            "total_recovery_amount": float(total_recovery),
            "recovery_rate": round(float(total_recovery) / float(total_claim) * 100, 2) if total_claim > 0 else 0,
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
    
    elif "仲裁" in message or "劳动" in message:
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


def build_case_context(case_id: int, db: Session) -> str:
    case = db.query(Case).filter(Case.id == case_id, Case.is_active == True).first()
    if not case:
        return ""

    context_parts = []
    context_parts.append("========== 案件基本信息 ==========")
    context_parts.append(f"案号：{case.case_number or '暂无'}")
    context_parts.append(f"案件名称：{case.case_name or '暂无'}")
    context_parts.append(f"案件类型：{case.case_type or '暂无'}")
    context_parts.append(f"风险等级：{case.risk_level or '暂无'}")
    context_parts.append(f"当前阶段：{case.stage or '暂无'}")
    context_parts.append(f"管辖法院：{case.court_name or '暂无'}")
    context_parts.append(f"法院案号：{case.case_number_court or '暂无'}")
    context_parts.append("")
    context_parts.append("========== 当事人信息 ==========")
    context_parts.append(f"原告/申请人：{case.plaintiff or '暂无'}")
    context_parts.append(f"被告/被申请人：{case.defendant or '暂无'}")
    context_parts.append(f"第三人：{case.third_party or '暂无'}")
    context_parts.append(f"承办律师/团队：{case.handlers or '暂无'}")
    context_parts.append("")
    context_parts.append("========== 金额信息 ==========")
    context_parts.append(f"标的额：{float(case.subject_amount) if case.subject_amount else 0:,.2f} 元")
    context_parts.append(f"诉请金额：{float(case.claim_amount) if case.claim_amount else 0:,.2f} 元")
    context_parts.append(f"回款金额：{float(case.recovery_amount) if case.recovery_amount else 0:,.2f} 元")
    context_parts.append(f"律师费：{float(case.lawyer_fee) if case.lawyer_fee else 0:,.2f} 元")
    context_parts.append("")
    context_parts.append("========== 时间信息 ==========")
    context_parts.append(f"立案日期：{case.filing_date.isoformat() if case.filing_date else '暂无'}")
    context_parts.append(f"一审开庭日期：{case.first_instance_date.isoformat() if case.first_instance_date else '暂无'}")
    context_parts.append(f"二审开庭日期：{case.second_instance_date.isoformat() if case.second_instance_date else '暂无'}")
    context_parts.append(f"再审日期：{case.retrial_date.isoformat() if case.retrial_date else '暂无'}")
    context_parts.append(f"执行日期：{case.execution_date.isoformat() if case.execution_date else '暂无'}")
    context_parts.append(f"结案日期：{case.closed_date.isoformat() if case.closed_date else '暂无'}")
    context_parts.append("")
    context_parts.append("========== 案件描述 ==========")
    context_parts.append(f"案件摘要：{case.summary or '暂无'}")
    context_parts.append(f"当前状态：{case.current_status or '暂无'}")
    context_parts.append(f"下一步行动：{case.next_action or '暂无'}")
    context_parts.append(f"财产保全情况：{case.property_preservation or '暂无'}")

    documents = db.query(Document).filter(Document.case_id == case_id).all()
    context_parts.append("")
    context_parts.append("========== 附件材料清单 ==========")
    if documents:
        court_docs = [d for d in documents if (d.document_category or '其他') == '法院文书']
        our_docs = [d for d in documents if (d.document_category or '其他') == '我方材料']
        opponent_docs = [d for d in documents if (d.document_category or '其他') == '对方材料']
        third_docs = [d for d in documents if (d.document_category or '其他') == '第三方材料']
        other_docs = [d for d in documents if (d.document_category or '其他') not in ['法院文书', '我方材料', '对方材料', '第三方材料']]

        if court_docs:
            context_parts.append("【法院文书】")
            for doc in court_docs:
                context_parts.append(f"  - {doc.document_name}")
        if our_docs:
            context_parts.append("【我方材料】")
            for doc in our_docs:
                context_parts.append(f"  - {doc.document_name}")
        if opponent_docs:
            context_parts.append("【对方材料】")
            for doc in opponent_docs:
                context_parts.append(f"  - {doc.document_name}")
        if third_docs:
            context_parts.append("【第三方材料】")
            for doc in third_docs:
                context_parts.append(f"  - {doc.document_name}")
        if other_docs:
            context_parts.append("【其他材料】")
            for doc in other_docs:
                context_parts.append(f"  - {doc.document_name}")
    else:
        context_parts.append("（暂无附件材料）")

    progress_records = db.query(CaseProgress).filter(CaseProgress.case_id == case_id).order_by(CaseProgress.progress_date.desc()).all()
    context_parts.append("")
    context_parts.append("========== 案件进展记录 ==========")
    if progress_records:
        for pr in progress_records[:10]:
            context_parts.append(f"[{pr.progress_date}] {pr.stage or '无阶段'}：{pr.content}")
    else:
        context_parts.append("（暂无进展记录）")

    return "\n".join(context_parts)


LEGAL_KNOWLEDGE_BASE = """
【典型案件办案心得】
1. 合同纠纷：审查合同签订主体资格、合同效力、履行情况；重点关注违约金约定是否过高（超过实际损失30%可请求调减）；注意诉讼时效为3年，从知道或应当知道权利被侵害之日起算。
2. 民间借贷：必须审查借款交付凭证（转账记录优先），现金交付需有收条或见证人；利息约定不得超过LPR四倍；注意"套路贷"、虚假诉讼的识别与防范。
3. 劳动争议：仲裁前置是必经程序，时效1年；经济补偿金按N或N+1计算，违法解除为2N；加班费举证责任在劳动者，但用人单位掌握证据的由用人单位举证。
4. 交通事故：责任认定以交警事故认定书为准，但有相反证据可推翻；赔偿项目包括医疗费、误工费、护理费、残疾赔偿金等；注意交强险优先赔付、商业险补充。
5. 建设工程：实际施工人可直接起诉发包人（突破合同相对性）；工程质量缺陷责任期一般为2年，主体结构为设计年限；优先受偿权行使期限为18个月。
6. 知识产权：商标侵权以混淆可能性为判断标准；专利侵权采用全面覆盖原则；著作权自创作完成即产生，登记仅为初步证明；赔偿可适用惩罚性赔偿（1-5倍）。

【合同审查与谈判专业框架】
一、合同审查四步法：
  1. 结构识别：先读标题和附件，识别主合同+附属文件（DPA、SLA、Order Form等），再逐条审查。
  2. Deal-breaker检查：先检查团队"绝不接受"条款（如无限责任、IP转让、数据训练权），发现即置顶 flagged。
  3. 逐条比对：将合同条款与团队playbook标准位置、可接受fallback、绝不接受清单逐条比对。
  4. 升级路由：根据金额阈值、条款偏离程度、自动触发项确定审批人。
二、责任上限审查四维度（金额是最不重要的部分）：
  1. 直接vs间接/附带损失：上限是否仅覆盖直接损失？间接损失是否被排除或单独上限？
  2. 上限基数：必须逐字引用——"过去12个月已付费用"、"当前订单金额"、"总费用"差异可达数量级。
  3. 上限-例外交互：数据泄露、IP赔偿、保密违约是否被 carveout 在上限之外？ carveout 后实际 capped 范围是否还有意义？
  4. 管辖法差异：CA §16600禁止竞业限制、欧盟UCTA限制免责条款、部分州限制过失赔偿免责。
三、NDA快速分级（GREEN/YELLOW/RED）：
  - GREEN：完全符合playbook，可直接签署。
  - YELLOW：1-2项偏离playbook但非绝对禁止项，需律师针对性审查。
  - RED：触及"绝不接受"清单或结构不符（如名为NDA实为服务协议），停止签署先谈法律。
四、SaaS/订阅协议特殊关注点：
  - 自动续费：通知窗口期、取消方式、续费价格机制（固定/CPI/自由裁量）。
  - 数据出口：格式（开放标准/专有）、可用时间窗口、费用、删除认证。
  - 子处理商：当前列表、变更通知期、异议权。
  - AI/ML数据权利：明确禁止客户数据用于模型训练，检查"服务改进"、"使用数据"等兜底条款。

【尽职调查与证据分析框架】
一、VDR文档审查原则：
  1. 先建清单：按类别（公司组织、重大合同、IP、劳动、诉讼）建立审查清单。
  2. 重要性过滤：按金额阈值排序，优先审查高价值合同和关键文件。
  3. 问题提取标准模板：
     Issue #N: [标题]
     Category: [类别]
     Severity: [🔴影响交易价值或结构 / 🟡需关注可解决 / 🟢归档备注]
     Documents: [文件路径]
     Finding: [文件内容+为何重要]
     Recommendation: [价格调整/赔偿/同意/陈述保证/退出]
二、重大合同审查要点：
  - 控制权变更条款（是否触发？是否需同意？）
  - 转让限制（能否随交易转移？）
  - 独家/竞业限制（是否限制买方业务？）
  - 最惠国条款（定价约束）
  - 终止权（对方能否因交易退出？）
  - 异常赔偿或责任敞口
三、诉讼风险审查：
  - 未决事项及准备金
  - 威胁性索赔
  - 监管调查
  - 模式化诉讼（消费者集体诉讼等）
  - 继任者责任：即使在资产交易中，"事实合并"、"单纯延续"、"产品线"原则仍可转移责任。

【风险评级与升级机制】
一、双轴严重度评估（每项发现同时评估）：
  - 法律风险：🔴 Critical（不修正不签） | 🟠 High（强烈推动，不修正则升级） | 🟡 Medium（首轮推动，最后可接受） | 🟢 Low（备注，不消耗谈判资本）
  - 业务摩擦：🔴 阻断交易 | 🟠 拖慢交易 | 🟡 困扰客户 | 🟢 无感知
二、升级决策树：
  1. 是否自动触发项（无限责任、IP转让等）→ 是→ 直接升级至指定审批人
  2. 合同金额是否超审批权限 → 是→ 升级至对应金额权限人
  3. 条款偏离是否在playbook fallback范围内 → 否→ 升级至可批准非标准条款人
  4. 不确定时→ 升级（升级成本~30秒，漏升级成本可能是一份未批准条款）
三、审批请求草稿模板：
  - 问题描述（对方要求、为何超出标准、实际风险）
  - 合同原文引用
  - 我方playbook立场
  - 选项：接受/回推具体语言/退出
  - 建议及决策截止日

【法律研究方法论】
一、研究问题框架化：
  1. 将用户问题转化为清晰法律研究问题。
  2. 确定管辖区域（最多3个）。
  3. 区分：判例法解释、成文法适用、辩护要素、未决问题的正反论证。
二、来源可信度分级：
  - [Westlaw/CourtListener]：高可信度，可直接引用。
  - [法规/监管机构网站]：高可信度，注意时效性。
  - [网络搜索—需核实]：中等可信度，需与原始来源核对。
  - [模型知识—需核实]：最高需核实风险，优先检查。
  - [用户提供]：需独立验证。
三、引用规则：
  - 每个法条引用必须标注来源标签。
  - 禁止静默补充：若研究工具返回结果稀少，必须报告并停止，不得用网络搜索或模型知识填补而不告知。
  - 不同意用户引用的法条时：引用原文或拒绝定性，不得编造法条内容。

【内部调查与证据保全框架】
一、调查启动检查清单：
  1. 是否律师主导？（决定工作成果保护适用性）
  2. 指控/关注点、投诉人、被调查人、时间范围。
  3. 调查类型：HR（骚扰/歧视/报复）、财务违规、高管不当行为、举报人报复。
  4. 工会/集体谈判协议？→ Weingarten权利可能适用。
  5. 公共部门雇主？→ Garrity被迫陈述免疫规则适用。
二、证据来源清单（HR调查示例）：
  - 投诉人访谈、被调查人访谈、证人访谈
  - 邮件/即时通讯审查
  - HR记录（绩效历史、既往投诉、既往处分）
  - 比较数据（类似情况如何处理）
  - 相关政策（行为准则、举报程序——以被指控行为发生时的版本为准）
三、特权保护注意事项：
  - 标记本身不创造特权——实际特权取决于是否律师主导、文件创建目的、后续使用/披露方式。
  - 分发超出特权圈（转发给非律师、抄送HR未限定范围、交给业务方）可能放弃整个调查的特权。

【常用核心法律条文汇编】
一、基础民事法律：
- 《民法典》第143条（民事法律行为有效要件）、第153条（违反强制性规定及公序良俗的无效）、第509条（合同履行原则）、第577条（违约责任）、第585条（违约金调整——超过实际损失30%可请求调减）、第590条（不可抗力）、第1165条（过错责任原则）、第1184条（财产损失计算——按损失发生时的市场价格）、第1191条（用人单位替代责任）、第1192条（个人劳务关系责任）、第1203条（产品责任——被侵权人可向生产者或销售者请求赔偿）
- 《民法典》合同编第470-490条（合同订立规则）、第563条（法定解除权）、第564条（解除权行使期限）、第566条（合同解除后果）、第567条（结算和清理条款独立性）
- 《民法典》物权编第209条（不动产登记生效主义）、第215条（物权变动与合同效力区分原则）、第311条（善意取得）
- 《民法典》侵权责任编第1168条（共同侵权）、第1170条（共同危险行为）、第1171条（累积因果关系）、第1182条（侵害人身权益的财产损失计算）

二、民事诉讼程序：
- 《民事诉讼法》第122条（起诉条件——原告适格、明确被告、具体诉求和事实理由、属于法院受理范围和管辖）、第127条（受理与立案）、第145条（撤诉）、第164条（一审普通程序审限6个月）、第171条（上诉期限——判决15日/裁定10日）、第207条（再审条件）、第239条（申请执行期限2年——从法律文书规定履行期间最后一日起算）、第256条（执行终结情形）
- 《最高人民法院关于适用〈中华人民共和国民事诉讼法〉的解释》第91条（举证责任分配——主张法律关系存在的当事人承担举证责任）、第108条（高度盖然性证明标准）、第116条（电子数据作为证据）、第252条（执行和解）
- 《最高人民法院关于民事诉讼证据的若干规定》第2条（举证责任）、第4条（自认规则）、第14条（电子数据范围）、第85条（证据证明力判断）、第88条（证据综合审查判断）、第90条（证明妨害）

三、劳动与雇佣：
- 《劳动合同法》第10条（书面劳动合同）、第14条（无固定期限劳动合同）、第22条（服务期）、第23条（竞业限制）、第38条（劳动者单方解除——未及时足额支付报酬、未缴纳社保等）、第39条（用人单位单方解除——试用期不合格、严重违纪等）、第40条（无过失性解除——医疗期满不能工作、不能胜任工作、客观情况重大变化）、第41条（经济性裁员）、第42条（禁止解除情形——职业病、工伤、孕期产期哺乳期等）、第46条（经济补偿情形）、第47条（补偿标准——N，月工资高于当地平均工资3倍的按3倍封顶且年限不超过12年）、第48条（违法解除后果）、第87条（违法解除赔偿金2N）
- 《劳动合同法》第50条（离职手续——出具证明、15日内办理社保转移）、第85条（加付赔偿金——逾期不支付按应付金额50%-100%加付）
- 《工伤保险条例》第14条（工伤认定情形）、第15条（视同工伤）、第33条（停工留薪期）、第37条（工亡补助金——上一年度全国城镇居民人均可支配收入的20倍）
- 《劳动争议调解仲裁法》第27条（仲裁时效1年——从知道或应当知道权利被侵害之日起算）、第43条（仲裁审限45日+15日延长）、第47条（一裁终局——小额争议、执行国家标准争议）、第48-50条（不服仲裁的起诉期限15日）

四、建设工程与房地产：
- 《建筑法》第26条（禁止挂靠、转包、违法分包）、第28条（禁止转包）、第29条（合法分包条件——主体结构必须自行完成）
- 《招标投标法》第3条（强制招标范围）、第33条（串通投标禁止）、第46条（招标人和中标人应订立书面合同——不得订立背离合同实质性内容的其他协议）
- 《建设工程质量管理条例》第25条（禁止转包和违法分包）、第78条（违法分包认定标准）
- 《最高人民法院关于审理建设工程施工合同纠纷案件适用法律问题的解释（一）》第1条（合同无效情形——无资质、挂靠、未招标、中标无效）、第2条（合同无效但工程验收合格可参照约定折价补偿）、第19-23条（工程量、价款、利息）、第26条（实际施工人可向发包人主张权利——突破合同相对性）、第43条（实际施工人权利——发包人在欠付工程款范围内承担责任）
- 《民法典》第807条（建设工程价款优先受偿权——行使期限18个月，自发包人应当给付建设工程价款之日起算）

五、知识产权：
- 《商标法》第57条（商标侵权——混淆可能性判断）、第63条（赔偿计算——实际损失/侵权获利/许可费倍数/法定赔偿500万以下）、第64条（合法来源抗辩）
- 《专利法》第11条（专利侵权——未经许可实施专利）、第64条（权利要求解释）、第65条（赔偿计算——同上，法定赔偿3万-500万）、第71条（惩罚性赔偿——故意侵权且情节严重，1-5倍）
- 《著作权法》第10条（著作财产权）、第24条（合理使用）、第47条（技术措施保护）、第54条（赔偿计算——同上，法定赔偿500元-500万）
- 《反不正当竞争法》第6条（混淆行为）、第9条（商业秘密——秘密性、价值性、保密措施）、第17条（赔偿计算——同上，法定赔偿500万以下）

六、侵权与产品责任：
- 《产品质量法》第41条（生产者免责情形——未流通、流通时缺陷不存在、科技水平不能发现）、第43条（产品责任受害人求偿——可向生产者或销售者请求赔偿）、第46条（缺陷定义——不合理危险）
- 《消费者权益保护法》第55条（欺诈三倍赔偿——退一赔三，最低500元）、第55条第2款（明知缺陷仍提供造成死亡或健康严重损害——二倍惩罚性赔偿）
- 《食品安全法》第148条（不符合食品安全标准——退一赔十，最低1000元）
- 《道路交通安全法》第76条（交通事故赔偿规则——交强险优先、过错责任）
- 《消防法》第51条（火灾事故认定书性质——证据之一，非终局认定，当事人可申请复核）

七、公司、合同与商事：
- 《公司法》第20条（法人人格否认——滥用法人独立地位和股东有限责任逃避债务）、第21条（关联交易损害公司利益）、第148条（董事高管忠实义务和竞业禁止）、第149条（董事高管赔偿责任）、第182条（公司解散——持有10%以上表决权股东可请求法院解散）
- 《合同法》（已废止，相关内容并入民法典）关键条款精神：第52条（合同无效情形）、第54条（可撤销合同——重大误解、显失公平、欺诈胁迫）、第114条（违约金调整）
- 《担保法》（已废止，相关内容并入民法典）关键条款精神：保证方式约定不明按一般保证、保证期间约定不明为主债务履行期届满之日起6个月
- 《票据法》第13条（票据抗辩切断）、第61条（追索权行使）

八、执行与保全：
- 《民事诉讼法》第100-105条（财产保全——诉前/诉中）、第106条（先予执行）、第224条（执行管辖）、第227条（执行异议）、第230条（执行和解）、第239条（申请执行期限2年）、第256条（终结执行）、第257条（终结本次执行程序）
- 《最高人民法院关于人民法院民事执行中查封、扣押、冻结财产的规定》第14条（共有财产查封）、第28条（轮候查封）
- 《最高人民法院关于公布失信被执行人名单信息的若干规定》第1条（纳入失信名单条件）
- 《最高人民法院关于限制被执行人高消费及有关消费的若干规定》第3条（限制高消费情形）

九、刑事与行政交叉：
- 《刑法》第163条（非国家工作人员受贿罪）、第164条（对非国家工作人员行贿罪）、第224条（合同诈骗罪）、第271条（职务侵占罪）、第272条（挪用资金罪）、第280条（伪造公司印章罪）
- 《行政处罚法》第36条（处罚时效2年——从违法行为发生之日起算）
- 《行政复议法》第9条（复议申请期限60日）、第20条（复议决定期限60日）

十、诉讼时效与期限：
- 普通诉讼时效：3年（《民法典》第188条）——自权利人知道或应当知道权利受到损害及义务人之日起算
- 最长保护期：20年（《民法典》第188条）——自权利受到损害之日起算
- 特殊时效：国际货物买卖合同和技术进出口合同争议4年（《民法典》第594条）
- 劳动争议仲裁时效：1年（《劳动争议调解仲裁法》第27条）
- 申请执行期限：2年（《民事诉讼法》第239条）
- 上诉期限：判决15日、裁定10日（《民事诉讼法》第171条）
- 建设工程价款优先受偿权行使期限：18个月（《民法典》第807条）
- 撤销权行使期限：知道或应当知道撤销事由之日起1年内，最长不超过行为发生之日起5年（《民法典》第152条）

【案件办理通用Checklist】
接案阶段：
□ 利益冲突审查（是否与现有客户冲突）
□ 风险告知书签署
□ 授权委托书签署（明确一般/特别授权）
□ 证据材料初步核对（原件/复印件）
□ 诉讼费/仲裁费预估及告知
□ 对方主体资格调查（工商信息、涉诉情况、失信情况）

立案阶段：
□ 管辖法院确认（级别管辖+地域管辖+专属管辖）
□ 起诉状/仲裁申请书定稿（诉讼请求必须明确具体金额）
□ 证据目录及页码编排（编页码！）
□ 财产保全申请（如需——诉前/诉中）
□ 送达地址确认书填写
□ 诉讼费缴纳及票据保管

庭审阶段：
□ 举证期限核对（逾期举证可能被拒或训诫罚款）
□ 质证意见准备（真实性、合法性、关联性、证明力）
□ 争议焦点归纳（提前准备，引导法庭聚焦）
□ 法庭辩论提纲（事实+法律+证据三层结构）
□ 最后陈述准备（简明扼要，重申核心诉求）
□ 调解方案准备（底线与最优方案）

执行阶段：
□ 申请执行期限（2年——从法律文书规定履行期间最后一日起算）
□ 财产线索调查（银行账户、房产、车辆、股权、应收账款）
□ 失信被执行人申请
□ 限制高消费申请
□ 执行和解方案（如需——注意担保条款和违约恢复执行）
□ 终本后财产线索定期复查

【敏华诉中铁一局建设工程合同纠纷案·办案心得】
一、案件类型：建设工程施工合同纠纷（违法分包/转包、工期延误、工程质量缺陷、工程款结算）
二、双方诉讼请求结构：
  原告（敏华）本诉8项：违法分包违约金839万、工期延误违约金1亿、逾期交付资料违约金1100万、检测费160万、甩项损失806万、质量缺陷修复415万、材料超耗180万、窗户变更损失305万。
  被告（中铁一局）反诉3项：欠付工程款4332万、变更增项3906万、利息73万、停工窝工500万。
三、六大争议焦点及对抗策略：
  1. 违法分包/转包：
     - 我方策略：收集七份分包/转包合同，证明中铁将工程整体转包给下属公司后再肢解分包给多家外部单位；申请律师调查令调取项目部人员社保记录，证明项目部人员也非中铁一局员工。
     - 证据要点：分包合同涵盖主体、钢结构、装饰等核心工程，远超劳务分包范围。
  2. 工期延误：
     - 我方核心证据：中铁两次出具《承诺函》（2023.2.2、2023.4.30），承认工期延误系自身原因并承诺违约金。
     - 对方抗辩：甲供材迟延、设计变更、疫情环保不可抗力。
     - 我方反驳：竣工验收备案时间（2024.10.23）为法定完工时间；疫情在签约时已存在，中铁作为专业单位应预见；监理例会纪要从未提及甲供材不足，反而多次催促中铁上报材料工程量。
     - 甲供材对抗关键：对方提料单存在"时空穿越"（发送日期晚于要求进场日期），证明提料单仅为招投标计划而非实际需求；加工厂照片证明材料积压爆仓，敏华材料远超中铁施工进度。
  3. 工程质量缺陷、甩项及未按图施工（窗户变更）：
     - 窗户变更：中铁主张敏华指令变更，证据为会议录音。我方反驳：葛朝明与铝材供应商聊天记录证明2022.11.1已下单明框型号，远早于敏华发现问题时间（2023.2.23），系葛朝明看错图纸擅自下单。铝材厂家出具情况说明印证。
     - 甩项：中铁主张双方协商一致。我方反驳：中铁对整改通知置之不理，敏华被迫自行出资聘请第三方完成。
  4. 材料超耗：双方曾对剩余材料协商（敏华主张62万，中铁报价53万），差价未成交，拟以鉴定为准。
  5. 逾期交付资料及检测费：
     - 合同约定中铁包报建、包验收、包资料移交并承担检测费。
     - 我方垫付检测费1,605,147.08元，有催告函、检测合同、付款凭证。
  6. 工程款及工程变更：
     - 第三方品智公司审核报告：变更增项送审1325万，审定仅703万；减项审减1686万，合计变更应在总价基础上减少983万。
四、证据组织经验：
  - 分14组证据系统提交，每组对应一个争议焦点。
  - 关键证据二次补充，形成证据链闭环（如窗户变更的时间线证据）。
  - 对对方证据进行精准质证（如提料单"时空穿越"问题）。
  - 善用监理例会纪要等第三方文件证明对方管理问题。
五、程序策略：
  - 申请4项司法鉴定：未施工部分造价、质量缺陷修复费用、材料超耗损失、工期顺延鉴定（含变更/甲供材/疫情/付款/天气五大因素）。
  - 申请律师调查令调取对方人员社保记录。

【湘潭火灾案·办案心得】
一、案件类型：财产损害赔偿纠纷（产品责任/火灾事故）
二、案件背景：
  - 2024年11月20日21时，湘潭红星美凯龙商场芝华仕展位东南角发生火灾。
  - 消防认定：起火原因为锂电池热失控引发火灾（2025.3.11重新认定书）。
  - 原告：东旭贸易、红星美凯龙湘潭分公司，索赔445万余元。
  - 被告：敏华控股、重庆敏华、嘉年名华、敏华惠州、刘志超（经销商）。
三、我方策略与材料清单管理：
  1. 委外合同管理：
     - 芙蓉所代理，基础代理费8万元，奖励费用与赔付金额挂钩（0-50万赔付奖励50万；50-100万奖励30万；>100万无奖励）。
     - 汉盛所张琳律师授权委托（2025.8.26）。
  2. 法院文书跟踪：
     - 应诉通知书（2025.7.1立案）、财产保全裁定（冻结450万）、传票（2026.1.27开庭）。
  3. 消防认定对抗：
     - 初次认定：不能排除锂电池热失控（2025.1.17）。
     - 复核申请：刘志超/向禾家具申请复核，认为事实不清（2025.1.21）。
     - 重新认定：明确起火原因为锂电池热失控（2025.3.11）。
     - 全面调查申请：请求法庭不予采信认定书，要求重新出具。理由包括：未穷尽合理可能、程序违法（未送达当事人剥夺复核权）、商场消防设施是否合规、消防管理制度是否健全等。
  4. 责任主体分散策略：
     - 向亿恒电子（充电宝生产商）发通知函，要求其承担全部赔偿责任（2025.6.2）。
     - 追加被告申请：追加亿恒公司为被告（2025.9.16）。
     - 追加第三人申请：追加亿恒公司为第三人（2025.9.26）。
     - 和解协议：亿恒、敏华、爱依家居馆达成和解，亿恒支付和解款（2025.4.29）。
  5. 答辩策略（产品责任抗辩）：
     - 充电宝与沙发为独立产品，非结构件。
     - 充电宝起火时沙发未接通电源。
     - 合同约定亿恒承担产品缺陷造成的第三方损失。
     - 亿恒充电宝获国家3C认证，敏华已尽销售者检验义务。
     - 引发事故的锂电池系亿恒生产。
  6. 证据材料分类管理：
     - 我方材料：通知函、追加被告/第三人申请书、答辩状、证据材料（供应商合同、3C认证、检验报告等）。
     - 对方材料：起诉状、证据材料（租赁合同、授权书、索赔函、损失明细等）。
     - 消防认定：火灾事故认定书、复核申请书、重新认定书。
     - 法院文书：应诉通知书、民事裁定书、传票。
     - 其他：和解协议、立项、资源维护。
四、关键时间节点：
  - 2024.11.20：火灾发生
  - 2025.1.17：初次火灾认定
  - 2025.1.20：答辩状、全面调查申请出具
  - 2025.1.21：复核申请
  - 2025.3.11：重新认定书（明确锂电池热失控）
  - 2025.4.29：和解协议签署
  - 2025.6.2：向亿恒发通知函
  - 2025.6.11：对方起诉状、证据材料
  - 2025.7.1：法院立案
  - 2025.7.15：财产保全裁定
  - 2025.8.12：应诉通知书
  - 2025.8.18：委托代理合同签署
  - 2025.8.26：授权委托书出具
  - 2025.9.15：传票（2026.1.27开庭）
  - 2025.9.16：追加被告申请
  - 2025.9.26：追加第三人申请
五、材料清单管理标准（以本案为范例）：
  序号 | 材料分类 | 材料名称 | 材料内容摘要 | 关键内容/条款摘录 | 签署/签收时间 | 备注 | 是否原件
  分类包括：委外合同、授权委托书、法院文书、消防认定、对方材料、我方材料、其他材料。
  每份材料需记录：关键内容摘录、时间、备注、是否原件。

【AI法律技能调用指南】
本系统已内置以下法律专业技能，当用户提出对应需求时，AI模型应按以下技能框架提供专业分析：

一、案件管理类技能：
- legal-matter-intake（案件受理）：新案件受理与冲突检查——统一收集案件识别信息、利益冲突、风险分级、重要性评估、外部律师、负责人、法律保留及关键日期。
- legal-matter-briefing（案件简报）：单个案件深度简报——当前态势、最新变化、下一个截止日期、未决问题和风险重新评估检查。
- legal-matter-update（案件更新）：向案件历史文件追加日期事件并刷新日志行——捕获新进展、状态变化、风险重新评估、截止日期变化和和解授权变化。
- legal-matter-close（案件关闭）：记录结果、最终敞口和经验教训，然后将其从活跃组合中归档而不删除记录。
- legal-portfolio-status（组合状态）：汇总案件组合状态——风险分布、即将到来的截止日期、陈旧案件、重要性总额、阶段分布和标记异常。

二、诉讼技能类：
- legal-demand-received（索赔函处理）：处理收到的索赔函——分类、分析、响应选项制定。
- legal-demand-draft（索赔函起草）：起草索赔函——特权检查、承认风险评估、合规性审查。
- legal-demand-intake（索赔函受理）：索赔函起草前的背景信息收集——当事人、事实、法律依据、策略和特权过滤。
- legal-chronology（时间线构建）：构建案件时间线——从文档中提取事件并标记重要性。
- legal-claim-chart（索赔图表）：构建或审查要素图表——每个单元格都有 pinpoint 引用，缺口检测是优先输出。
- legal-deposition-prep（庭审询问准备）：为证人 deposition 准备大纲——文件提取、主题组织和质证材料整理。
- legal-brief-drafter（简报起草）：按内部风格起草简报部分——每个事实都有引用，每个案例都经过检查，每个论点都与理论挂钩。
- legal-subpoena-triage（传票分类处理）：传票分类、分析范围/负担/特权、交叉检查案件台账，并生成异议框架、合规计划和截止日期日历。
- legal-privilege-log（特权日志审查）：特权日志初审——做出明显的特权判断，将困难的标记给律师审查而不做接近判断。
- legal-hold（法律保留管理）：管理法律保留通知的发布、刷新和释放，确保证据保全合规。

三、交易与合同技能类：
- legal-diligence（尽职调查）：读取VDR文档并按内部类别和重要性门槛提取问题，以内部备忘录格式生成发现。
- legal-closing-checklist（交割检查清单）：维护交割检查清单，跟踪状态、关键路径和距离交割的天数。
- legal-nda-review（保密协议审查）：快速分类收到的保密协议为GREEN/YELLOW/RED。
- legal-saas-review（SaaS协议审查）：审查SaaS订阅协议——自动续期、价格上涨、数据可移植性、正常运行时间SLA和子处理商权利。
- legal-termination-review（员工离职审查）：高风险标记检测、按管辖区的遣散费+释放和最终支付时间。

四、调查与合规技能类：
- legal-internal-investigation（内部调查）：管理内部调查——特权调查日志、文档处理、来源覆盖跟踪、日志问答、备忘录起草和受众摘要。
- legal-product-launch（产品发布审查）：全面产品发布审查——对照框架和风险校准进行完整审查。
- legal-risk-assessment（风险评估）：对单个功能或产品区域进行更深入的风险评估——结构化分析。
- legal-is-this-a-problem（快速法律问题判断）：快速"这是问题吗？"回答——针对快速问题，根据风险校准进行模式匹配。

技能调用原则：
1. 当用户问题明确匹配某个技能描述时，优先按该技能框架输出。
2. 技能输出应结构化、可执行，包含具体步骤和检查清单。
3. 每个技能输出必须包含：适用场景、关键步骤、输出格式、风险提示。
4. 如用户问题涉及多个技能，应整合输出，标明各技能模块。
"""

def call_case_ai_summary(case_context: str) -> dict:
    system_prompt = "你是一位资深律师，同时也是本案承办团队的操作顾问。请从我作为案件具体操作者的角度出发，结合实务经验进行各维度分析。按以下五部分输出分析报告，每部分以【部分名称】开头。使用中文，纯文本格式，不要markdown。"

    structure_hint = """
【案件摘要】
从我作为承办人的视角概述案件背景、当事人、争议焦点、当前阶段，点明需要我重点关注的事项。

【双方诉讼请求对照表】
按照以下格式输出双方诉讼请求对照表，必须包含每项诉求的具体金额（赔偿款、违约金、损失、利息等）：
原告（我方）诉讼请求（含金额） | 被告（对方）诉讼请求/反诉请求（含金额）
1. xxx（金额：xxx元） | 1. xxx（金额：xxx元）
2. xxx（金额：xxx元） | 2. xxx（金额：xxx元）
...

【双方证据对抗详表】
按照以下格式输出双方证据对抗详表，每个争议焦点一行，必须包含涉及金额的信息，并且每一项都必须附带相关法律依据：
争议焦点 | 对方观点及举证（含金额、法律依据） | 我方观点及举证（含金额、法律依据）
一、xxx | 核心主张：xxx（金额：xxx元） 关键证据：xxx 法律依据：《xxx法》第xxx条 | 核心反驳：xxx（金额：xxx元） 关键证据：xxx 法律依据：《xxx法》第xxx条
二、xxx | 核心主张：xxx（金额：xxx元） 关键证据：xxx 法律依据：《xxx法》第xxx条 | 核心反驳：xxx（金额：xxx元） 关键证据：xxx 法律依据：《xxx法》第xxx条
...
对抗重点（如有）：
[重点争议] | 对方主张：xxx（金额：xxx元） 法律依据：《xxx法》第xxx条 | 我方反驳：xxx（金额：xxx元） 法律依据：《xxx法》第xxx条

【案件材料清单】
按照以下格式输出案件材料清单：
序号 | 材料分类 | 材料名称 | 材料内容摘要 | 关键内容/条款摘录 | 时间 | 备注 | 是否原件
1 | 法院文书 | xxx | xxx | xxx | xxx | xxx | 是/否
2 | 我方材料 | xxx | xxx | xxx | xxx | xxx | 是/否
3 | 对方材料 | xxx | xxx | xxx | xxx | xxx | 是/否
4 | 第三方材料 | xxx | xxx | xxx | xxx | xxx | 是/否
...
分类包括：委外合同、授权委托书、法院文书、消防认定、对方材料、我方材料、第三方材料、其他材料。
每份材料需记录：关键内容摘录、时间、备注、是否原件。

【法律风险分析】
一、法律条款解读：核心法条、概念解释、适用性，提示我需要重点引用的法律依据。
二、类案检索分析：典型案例、裁判规则、异同对比，为我提供可参考的裁判思路。
三、胜诉可能性评估：胜诉概率、关键因素、风险点，从操作层面给出我的策略建议、证据补强方案和谈判建议。"""

    full_prompt = f"{system_prompt}\n\n{structure_hint}\n\n法律知识库：\n{LEGAL_KNOWLEDGE_BASE}\n\n案件信息：\n{case_context}\n\n请结合上述法律知识库，从我作为案件具体操作者的角度，严格按照上述五部分格式输出分析报告："

    last_error = None
    for attempt in range(3):
        try:
            with httpx.Client(timeout=httpx.Timeout(600.0, connect=30.0)) as client:
                response = client.post(
                    f"{OLLAMA_BASE_URL}/api/chat",
                    json={
                        "model": OLLAMA_MODEL,
                        "messages": [
                            {"role": "system", "content": system_prompt},
                            {"role": "user", "content": full_prompt}
                        ],
                        "temperature": 0.3,
                        "max_tokens": 4000,
                        "stream": False
                    }
                )

                if response.status_code == 200:
                    result = response.json()
                    content = result.get("message", {}).get("content", "")
                    if content and len(content.strip()) > 50:
                        return parse_ai_summary(content)
                    last_error = "AI返回内容为空或过短"
                elif response.status_code == 502:
                    last_error = "AI服务暂时不可用(502)"
                else:
                    last_error = f"AI服务响应错误: {response.status_code}"
        except httpx.ConnectError as e:
            last_error = f"无法连接到AI服务: {str(e)}"
        except httpx.TimeoutException:
            last_error = "AI服务响应超时"
        except Exception as e:
            last_error = f"AI服务调用失败: {str(e)}"

        if attempt < 2:
            import time
            time.sleep(2)

    return {
        "case_summary": f"AI分析失败，{last_error}。请检查Ollama服务是否正常运行，或稍后重试。",
        "document_list": "",
        "claim_comparison": "",
        "legal_risk_analysis": ""
    }


def parse_ai_summary(content: str) -> dict:
    sections = {
        "case_summary": "",
        "document_list": "",
        "claim_comparison": "",
        "legal_risk_analysis": ""
    }

    markers = [
        ("case_summary", ["【案件摘要】", "案件摘要", "一、案件摘要"]),
        ("claim_comparison", ["【双方诉讼请求对照表】", "【双方证据对抗详表】", "双方诉讼请求对照表", "双方证据对抗详表", "诉求对比", "三、诉求对比"]),
        ("document_list", ["【案件材料清单】", "案件材料清单", "材料清单", "二、案件材料清单"]),
        ("legal_risk_analysis", ["【法律风险分析】", "法律风险分析", "四、法律风险分析"]),
    ]

    current_key = None
    lines_buffer = []

    for line in content.split('\n'):
        stripped = line.strip()
        found_marker = False
        for key, marker_list in markers:
            for marker in marker_list:
                if marker in stripped:
                    if current_key and lines_buffer:
                        sections[current_key] = '\n'.join(lines_buffer).strip()
                    current_key = key
                    lines_buffer = []
                    found_marker = True
                    break
            if found_marker:
                break

        if not found_marker and current_key:
            lines_buffer.append(line)

    if current_key and lines_buffer:
        sections[current_key] = '\n'.join(lines_buffer).strip()

    for key in sections:
        if not sections[key]:
            sections[key] = "AI未生成此部分内容，请稍后重试。"

    return sections


def call_case_ai_summary_with_model(case_context: str, model: str) -> dict:
    if model in ('gpt', 'groq', 'kimi'):
        # TODO: 接入真实GPT/Groq/Kimi API
        # 目前暂时使用本地Ollama模型代理
        return call_case_ai_summary(case_context)
    return call_case_ai_summary(case_context)


@router.post("/case-summary", response_model=CaseSummaryResponse)
def case_summary(
    request: CaseSummaryRequest,
    current_user: User = Depends(get_default_user),
    db: Session = Depends(get_db)
):
    case_context = build_case_context(request.case_id, db)
    if not case_context:
        raise HTTPException(status_code=404, detail="案件不存在")

    result = call_case_ai_summary_with_model(case_context, request.model or 'local')

    return CaseSummaryResponse(
        case_summary=result["case_summary"],
        document_list=result["document_list"],
        claim_comparison=result["claim_comparison"],
        legal_risk_analysis=result["legal_risk_analysis"]
    )
