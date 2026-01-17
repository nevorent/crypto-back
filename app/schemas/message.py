from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class DocumentInfo(BaseModel):
    id: int
    filename: str
    status: str

    class Config:
        from_attributes = True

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