from typing import List
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi import UploadFile

from app.core.extensions import BusinessRuleViolation, EntityNotFound, PermissionDenied
from app.models.document import Document
from app.models.user import User
from app.repositories.document_repository import DocumentRepository
from app.schemas.document import DocumentInfoOut, DocumentOut


class DocumentService:
    def __init__(self, db: AsyncSession):
        self.doc_repo = DocumentRepository(db)


    async def upload_document(self, file: UploadFile, user: User) -> DocumentInfoOut:
        # Read a chunk to validate
        head = await file.read(4)
        await file.seek(0)

        if head != b'%PDF':
            raise BusinessRuleViolation("Invalid file format. Only PDF files are allowed.")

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

        doc = await self.doc_repo.create(db_doc)

        return DocumentInfoOut(
            id=doc.id,
            filename=doc.filename,
            status=doc.status,
            created_at=doc.created_at
        )
    

    async def get_user_documents(self, user_id: int) -> List[DocumentOut]:
        return [
            DocumentOut(
                id=doc.id,
                filename=doc.filename,
                status=doc.status,
                created_at=doc.created_at,
                mime_type=doc.mime_type
            )
        for doc in await self.doc_repo.get_all_by_owner(user_id)
    ]
        

    async def delete_document(self, document_id: int, current_user_id: int):
        doc = await self.doc_repo.get_by_id(document_id)

        if not doc:
            raise EntityNotFound("Document")
        if doc.owner_id != current_user_id:
            raise PermissionDenied("You do not have permission to delete this document")
        
        await self.doc_repo.delete(doc)
    

    async def get_document_by_id(self, document_id: int) -> Document:
        return await self.doc_repo.get_by_id(document_id)
    

    async def get_document_content(self, document_id: int) -> bytes:
        return await self.doc_repo.get_document_content(document_id)
    

    async def is_user_eligible_for_download(self, user_id: int, document: Document) -> bool:
        if not (document.owner_id == user_id):
            return False
        
        return True