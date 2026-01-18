from pydantic import BaseModel
from datetime import datetime
from typing import Optional

from app.schemas.document import DocumentInfo


class MessageOut(BaseModel):
    id: int
    sender_id: int
    receiver_id: int
    content: Optional[str] = None
    sent_at: datetime
    document: DocumentInfo

    class Config:
        from_attributes = True


class MessageCreate(BaseModel):
    receiver_id: int
    document_id: int
    content: Optional[str] = None

    class Config:
        from_attributes = True