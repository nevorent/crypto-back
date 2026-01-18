from sqlalchemy import Column, Integer, ForeignKey, LargeBinary, DateTime, String
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.base_class import Base


class Signature(Base):
    __tablename__ = "signatures"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id"), nullable=False, unique=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    certificate_id = Column(Integer, ForeignKey("certificates.id"), nullable=True)
    padding_mode = Column(String, default="PKCS1v15")
    
    # The RSA signature bytes
    signature_data = Column(LargeBinary, nullable=False)

    signed_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationships
    document = relationship("Document", back_populates="signature", cascade="all, delete-orphan")
    user = relationship("User")