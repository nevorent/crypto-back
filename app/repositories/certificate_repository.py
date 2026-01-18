from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select

from app.models.pki import Certificate


class CertificateRepository:
    def __init__(self, db: AsyncSession):
        self.db = db


    async def create(self, cert: Certificate) -> Certificate:
        self.db.add(cert)
        await self.db.commit()
        await self.db.refresh(cert)
        return cert


    async def get_by_id(self, cert_id: int) -> Optional[Certificate]:
        return await self.db.get(Certificate, cert_id)


    async def get_active_by_user(self, user_id: int) -> Optional[Certificate]:
        stmt = select(Certificate).where(
            Certificate.user_id == user_id,
            Certificate.is_revoked == False
        ).order_by(Certificate.created_at.desc())
        
        result = await self.db.execute(stmt)
        return result.scalars().first()