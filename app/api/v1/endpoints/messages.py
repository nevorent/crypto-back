from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Any

from app.db.session import get_db
from app.api import deps
from app.services.message_service import MessageService
from app.schemas.message import MessageCreate, MessageOut
from app.models.user import User

router = APIRouter()

@router.post("/send", response_model=MessageOut)
async def send_message(
    msg_in: MessageCreate,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    service = MessageService(db)
    return await service.send_message(msg_in, current_user.id)

@router.get("/{partner_id}", response_model=List[MessageOut])
async def get_chat_history(
    partner_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    service = MessageService(db)
    return await service.get_conversation(current_user.id, partner_id)