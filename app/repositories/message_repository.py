from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import or_, and_
from sqlalchemy.orm import selectinload

from app.models.message import Message


class MessageRepository:
    def __init__(self, db: AsyncSession):
        self.db = db


    async def create(self, message: Message) -> Message:
        self.db.add(message)
        await self.db.commit()
        await self.db.refresh(message)
        return message


    async def get_conversation(self, user_a: int, user_b: int) -> List[Message]:
        stmt = select(Message).where(
            or_(
                and_(Message.sender_id == user_a, Message.receiver_id == user_b),
                and_(Message.sender_id == user_b, Message.receiver_id == user_a)
            )
        ).order_by(Message.sent_at.asc()).options(selectinload(Message.document))

        result = await self.db.execute(stmt)
        return result.scalars().all()
    
    
    async def is_receiver(self, document_id: int, user_id: int) -> bool:
        stmt = select(Message).where(
            Message.document_id == document_id,
            Message.receiver_id == user_id
        )
        result = await self.db.execute(stmt)
        return result.scalars().first() is not None