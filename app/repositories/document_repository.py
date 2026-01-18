from typing import List, Optional
from sqlalchemy import delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.future import select
from sqlalchemy.orm import selectinload

from app.models.document import Document
from app.models.signature import Signature
from app.core.security_storage import storage_cipher


class DocumentRepository:
    def __init__(self, db: AsyncSession):
        self.db = db


    async def get_by_id(self, document_id: int) -> Optional[Document]:
        stmt = select(Document).options(selectinload(Document.signature)).where(Document.id == document_id)
        result = await self.db.execute(stmt)
        doc = result.scalars().first()

        if doc:
            try:
                decrypted_content = storage_cipher.decrypt(doc.content)
                doc.content = decrypted_content
            except Exception:
                return None
        return doc


    async def get_all_by_owner(self, owner_id: int) -> List[Document]:
        stmt = select(Document).where(Document.owner_id == owner_id)
        result = await self.db.execute(stmt)
        return result.scalars().all()


    async def create(self, document: Document) -> Document:
        encrypted_content = storage_cipher.encrypt(document.content)
        document.content = encrypted_content

        self.db.add(document)
        await self.db.commit()
        await self.db.refresh(document)

        document.content = storage_cipher.decrypt(encrypted_content)
        return document


    async def delete(self, document: Document) -> None:
        await self.db.delete(document)
        await self.db.commit()


    async def upsert_signature(self, signature: Signature) -> Signature:
        await self.db.execute(delete(Signature).where(Signature.document_id == signature.document_id))

        self.db.add(signature)
        await self.db.commit()
        await self.db.refresh(signature)
        return signature


    async def mark_as_signed(self, document_id: int) -> None:
        stmt = select(Document).where(Document.id == document_id)
        result = await self.db.execute(stmt)
        doc = result.scalars().first()
        if doc:
            doc.status = "signed"
            await self.db.commit()