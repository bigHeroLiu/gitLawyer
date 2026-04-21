import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from datetime import datetime
from app.core.database import SessionLocal
from app.core.security import get_password_hash
from app.models.models import User, UserRole

def create_initial_users():
    db = SessionLocal()
    
    users_data = [
        {
            "username": "admin",
            "email": "admin@company.com",
            "full_name": "张主任",
            "role": "部门负责人",
            "department": "法务部",
            "phone": "13800138000",
            "password": "admin123"
        },
        {
            "username": "lawyer1",
            "email": "lawyer1@company.com",
            "full_name": "李律师",
            "role": "承办人",
            "department": "法务部",
            "phone": "13800138001",
            "password": "lawyer123"
        },
        {
            "username": "lawyer2",
            "email": "lawyer2@company.com",
            "full_name": "王律师",
            "role": "承办人",
            "department": "法务部",
            "phone": "13800138002",
            "password": "lawyer123"
        },
        {
            "username": "manager",
            "email": "manager@company.com",
            "full_name": "赵总",
            "role": "管理层",
            "department": "公司管理层",
            "phone": "13800138003",
            "password": "manager123"
        },
    ]
    
    for user_data in users_data:
        existing_user = db.query(User).filter(User.username == user_data["username"]).first()
        if not existing_user:
            password = user_data.pop("password")
            user = User(
                **user_data,
                hashed_password=get_password_hash(password)
            )
            db.add(user)
            print(f"✓ 创建用户: {user_data['username']} ({user_data['role']})")
        else:
            print(f"- 用户已存在: {user_data['username']}")
    
    db.commit()
    db.close()
    print("\n✅ 初始化完成！")
    print("\n测试账号：")
    print("=" * 50)
    print("角色          | 用户名    | 密码")
    print("=" * 50)
    print("部门负责人    | admin     | admin123")
    print("承办人        | lawyer1   | lawyer123")
    print("承办人        | lawyer2   | lawyer123")
    print("管理层        | manager   | manager123")
    print("=" * 50)

if __name__ == "__main__":
    create_initial_users()
