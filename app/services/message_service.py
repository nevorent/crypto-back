from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy import or_, and_
from fastapi import HTTPException

from app.models.message import Message
from app.models.document import Document
from app.models.user import User
from app.schemas.message import MessageCreate

class MessageService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def send_message(self, msg_in: MessageCreate, sender_id: int):
        # Verify Document Ownership and Status
        doc = await self.db.get(Document, msg_in.document_id)
        if not doc:
            raise HTTPException(status_code=404, detail="Document not found")
        
        if doc.owner_id != sender_id:
            raise HTTPException(status_code=403, detail="You do not own this document")
        
        # Enforce "Send Only Signed" Rule
        if doc.status != "signed":
            raise HTTPException(status_code=400, detail="You can only send signed documents")
        
        # Verify Receiver Exists
        receiver = await self.db.get(User, msg_in.receiver_id)
        if not receiver:
            raise HTTPException(status_code=404, detail="Receiver user not found")
        
        # Create Message
        db_msg = Message(
            sender_id=sender_id,
            receiver_id=msg_in.receiver_id,
            document_id=msg_in.document_id,
            content=msg_in.content
        )
        self.db.add(db_msg)

        await self.db.commit()
        await self.db.refresh(db_msg)

        db_msg.document = doc

        return db_msg
    
    async def get_conversation(self, user_a: int, user_b: int):
        stmt = select(Message).where(
            or_(
                and_(Message.sender_id == user_a, Message.receiver_id == user_b),
                and_(Message.sender_id == user_b, Message.receiver_id == user_a)
            )
        ).order_by(Message.sent_at.asc())

        from sqlalchemy.orm import selectinload
        stmt = stmt.options(selectinload(Message.document))

        result = await self.db.execute(stmt)
        return result.scalars().all()

    async def is_user_receiver_of_document(self, user_id: int, document_id: int) -> bool:
        stmt = select(Message).where(
            Message.document_id == document_id,
            Message.receiver_id == user_id
        )
        result = await self.db.execute(stmt)
        return result.scalars().first() is not None