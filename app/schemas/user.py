from pydantic import BaseModel, EmailStr, Field
from datetime import datetime
from typing import Optional

from app.schemas.pki import PKIResponse


# Shared properties
class UserBase(BaseModel):
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=50)

    class Config:
        from_attributes = True


# Properties to receive via API on creation
class UserCreate(UserBase):
    password: str = Field(..., min_length=8)

    class Config:
        from_attributes = True


# Properties to return to client
class UserOut(UserBase):
    id: int
    is_active: bool
    created_at: datetime

    pki_identity: Optional[PKIResponse] = None

    class Config:
        from_attributes = True


class UserBasicInfo(BaseModel):
    id: int
    username: str
    email: EmailStr

    class Config:
        from_attributes = True