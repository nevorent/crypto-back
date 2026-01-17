from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import UploadFile
from app.models.document import Document
from app.models.user import User

class DocumentService:
    def __init__(self, db: AsyncSession):
        self.db = db

    async def upload_document(self, file: UploadFile, user: User) -> Document:
        # Read the file content into memory
        content = await file.read()

        # Create DB entry
        db_doc = Document(
            owner_id=user.id,
            filename=file.filename,
            mime_type=file.content_type,
            content=content,
            status="uploaded"
        )

        self.db.add(db_doc)
        await self.db.commit()
        await self.db.refresh(db_doc)

        return db_doc