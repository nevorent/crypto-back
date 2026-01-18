from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from typing import List, Any

from app.db.session import get_db
from app.api import deps
from app.services.message_service import MessageService
from app.services.websocket_manager import manager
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
    new_message = await service.send_message(msg_in, current_user.id)

    notification_payload = {
        "type": "new_message",
        "message": {
            "id": new_message.id,
            "sender_id": current_user.id,
            "receiver_id": new_message.receiver_id,
            "content": new_message.content,
            "document": {
                "id": new_message.document.id,
                "filename": new_message.document.filename,
                "status": new_message.document.status
            },
            "sent_at": str(new_message.sent_at)
        }
    }

    await manager.send_personal_message(notification_payload, new_message.receiver_id)
    await manager.send_personal_message(notification_payload, new_message.sender_id)

    return new_message


@router.get("/{partner_id}", response_model=List[MessageOut])
async def get_chat_history(
    partner_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    service = MessageService(db)
    return await service.get_conversation(current_user.id, partner_id)