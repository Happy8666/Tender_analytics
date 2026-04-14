from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import desc

from app.models.database import get_session
from app.models.user import User
from app.models.chat import Chat, Message
from app.services.auth_service import auth_service
from pydantic import BaseModel
from typing import List, Optional
from datetime import datetime

router = APIRouter(prefix="/chats", tags=["chats"])

class ChatMetaSchema(BaseModel):
    id: str
    title: str
    timestamp: datetime

class MessageSchema(BaseModel):
    role: str
    content: str
    result_json: Optional[dict] = None
    created_at: datetime

class ChatFullSchema(ChatMetaSchema):
    messages: List[MessageSchema]

@router.get("/", response_model=List[ChatMetaSchema])
async def get_user_chats(
    current_user: User = Depends(auth_service.get_current_user),
    db: AsyncSession = Depends(get_session)
):
    result = await db.execute(
        select(Chat).where(Chat.user_id == current_user.id).order_by(desc(Chat.timestamp))
    )
    return result.scalars().all()

@router.get("/{chat_id}", response_model=ChatFullSchema)
async def get_chat_details(
    chat_id: str,
    current_user: User = Depends(auth_service.get_current_user),
    db: AsyncSession = Depends(get_session)
):
    result = await db.execute(
        select(Chat).where(Chat.id == chat_id, Chat.user_id == current_user.id)
    )
    chat = result.scalar_one_or_none()
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
        
    # Get messages
    msg_result = await db.execute(
        select(Message).where(Message.chat_id == chat_id).order_by(Message.created_at)
    )
    messages = msg_result.scalars().all()
    
    return {
        "id": chat.id,
        "title": chat.title,
        "timestamp": chat.timestamp,
        "messages": messages
    }

@router.delete("/{chat_id}")
async def delete_chat(
    chat_id: str,
    current_user: User = Depends(auth_service.get_current_user),
    db: AsyncSession = Depends(get_session)
):
    result = await db.execute(
        select(Chat).where(Chat.id == chat_id, Chat.user_id == current_user.id)
    )
    chat = result.scalar_one_or_none()
    if not chat:
        raise HTTPException(status_code=404, detail="Chat not found")
        
    await db.delete(chat)
    await db.commit()
    return {"status": "deleted"}
