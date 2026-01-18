from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from app.db.base_class import Base


class Certificate(Base):
    __tablename__ = "certificates"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # X.509 Certificate fields
    serial_number = Column(String, unique=True, index=True, nullable=False)
    subject = Column(String, nullable=False)
    issuer = Column(String, nullable=False)

    # The actual certificate data (PEM format)
    pem_content = Column(Text, nullable=False)

    # Validity period
    valid_from = Column(DateTime(timezone=True), nullable=False)
    valid_to = Column(DateTime(timezone=True), nullable=False)

    # Revocation status (CRL logic)
    is_revoked = Column(Boolean, default=False)
    revocation_date = Column(DateTime(timezone=True), nullable=True)

    # Audit 
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationship to User
    user = relationship("User", back_populates="certificates")