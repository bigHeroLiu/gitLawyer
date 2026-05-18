import json
import os
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import User

router = APIRouter()

CONFIG_FILE = os.path.join(os.path.dirname(__file__), '..', 'email_config.json')


def load_email_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return {
        "smtp_host": "",
        "smtp_port": 587,
        "smtp_user": "",
        "smtp_password": "",
        "emails_from_email": "",
        "emails_from_name": "法务台账系统"
    }


def save_email_config(config: dict):
    with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
        json.dump(config, f, ensure_ascii=False, indent=2)


def load_email_recipients():
    recipients_file = os.path.join(os.path.dirname(__file__), '..', 'email_recipients.json')
    if os.path.exists(recipients_file):
        with open(recipients_file, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []


def save_email_recipients(recipients: list):
    recipients_file = os.path.join(os.path.dirname(__file__), '..', 'email_recipients.json')
    with open(recipients_file, 'w', encoding='utf-8') as f:
        json.dump(recipients, f, ensure_ascii=False, indent=2)


def send_email(to_email: str, subject: str, body: str, config: dict):
    msg = MIMEMultipart()
    msg['From'] = f"{config['emails_from_name']} <{config['emails_from_email']}>"
    msg['To'] = to_email
    msg['Subject'] = subject
    msg.attach(MIMEText(body, 'plain', 'utf-8'))

    try:
        server = smtplib.SMTP(config['smtp_host'], config['smtp_port'])
        server.starttls()
        server.login(config['smtp_user'], config['smtp_password'])
        server.send_message(msg)
        server.quit()
        return True, "邮件发送成功"
    except Exception as e:
        return False, f"邮件发送失败: {str(e)}"


@router.get("/email-config")
def get_email_config(current_user: User = Depends(get_current_user)):
    return load_email_config()


@router.post("/email-config")
def save_email_config_endpoint(
    config: dict,
    current_user: User = Depends(get_current_user)
):
    save_email_config(config)
    return {"message": "配置保存成功！请重启后端服务使配置生效"}


@router.post("/email-test")
def test_email(
    data: dict,
    current_user: User = Depends(get_current_user)
):
    config = load_email_config()
    to_email = data.get('to_email')
    if not to_email:
        raise HTTPException(status_code=400, detail="请提供测试收件邮箱")

    success, message = send_email(
        to_email,
        "测试邮件",
        "这是一封测试邮件，用于验证SMTP配置是否正确。",
        config
    )
    return {"success": success, "message": message}


@router.get("/email-recipients")
def get_email_recipients(current_user: User = Depends(get_current_user)):
    return load_email_recipients()


@router.post("/email-recipients")
def save_email_recipients_endpoint(
    data: dict,
    current_user: User = Depends(get_current_user)
):
    recipients = data.get('recipients', [])
    save_email_recipients(recipients)
    return {"message": "收件人保存成功", "recipients": recipients}


@router.post("/email-test-to-recipients")
def test_email_to_recipients(current_user: User = Depends(get_current_user)):
    config = load_email_config()
    recipients = load_email_recipients()
    active_recipients = [r for r in recipients if r.get('is_active', True)]

    if not active_recipients:
        raise HTTPException(status_code=400, detail="没有启用的收件人")

    success_count = 0
    fail_count = 0
    for recipient in active_recipients:
        success, _ = send_email(
            recipient['email'],
            "测试邮件",
            f"您好 {recipient['name']}，这是一封测试邮件。",
            config
        )
        if success:
            success_count += 1
        else:
            fail_count += 1

    return {
        "success": fail_count == 0,
        "message": f"发送完成：成功 {success_count} 封，失败 {fail_count} 封"
    }
