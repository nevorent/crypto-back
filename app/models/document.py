from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, LargeBinary
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.base_class import Base


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    filename = Column(String, nullable=False)
    mime_type = Column(String, nullable=False)

    # The actual file content stored in the DB
    content = Column(LargeBinary, nullable=False)

    # Status tracking
    status = Column(String, default="pending")

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    owner = relationship("User", back_populates="documents")
    signature = relationship("Signature", back_populates="document", uselist=False, cascade="all, delete-orphan")
    messages = relationship("Message", back_populates="document", cascade="all, delete-orphan")