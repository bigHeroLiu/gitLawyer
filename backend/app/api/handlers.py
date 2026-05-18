from typing import Optional, List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.security import get_current_user
from app.models.models import User
from app.schemas.schemas import HandlerCreate, HandlerUpdate, HandlerResponse
from app.models.models import Handler

router = APIRouter()


@router.get("/", response_model=List[HandlerResponse])
def get_handlers(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    handlers = db.query(Handler).filter(Handler.is_active == True).all()
    return handlers


@router.post("/", response_model=HandlerResponse)
def create_handler(
    handler: HandlerCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    existing = db.query(Handler).filter(Handler.name == handler.name).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="该承办人已存在"
        )
    new_handler = Handler(name=handler.name)
    db.add(new_handler)
    db.commit()
    db.refresh(new_handler)
    return new_handler


@router.put("/{handler_id}", response_model=HandlerResponse)
def update_handler(
    handler_id: int,
    handler_update: HandlerUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    handler = db.query(Handler).filter(Handler.id == handler_id).first()
    if not handler:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="承办人不存在"
        )
    if handler_update.name:
        existing = db.query(Handler).filter(Handler.name == handler_update.name, Handler.id != handler_id).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="该承办人已存在"
            )
        handler.name = handler_update.name
    db.commit()
    db.refresh(handler)
    return handler


@router.delete("/{handler_id}")
def delete_handler(
    handler_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    handler = db.query(Handler).filter(Handler.id == handler_id).first()
    if not handler:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="承办人不存在"
        )
    handler.is_active = False
    db.commit()
    return {"message": "承办人已删除"}
