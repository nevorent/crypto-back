from fastapi import APIRouter, Depends, UploadFile, File, Form
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Any

from app.db.session import get_db
from app.api import deps
from app.services.document_service import DocumentService
from app.services.signing_service import SigningService
from app.models.user import User

router = APIRouter()

@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    service = DocumentService(db)
    doc = await service.upload_document(file, current_user)

    return {
        "id": doc.id,
        "filename": doc.filename,
        "status": doc.status,
        "created_at": doc.created_at
    }

@router.post("/{document_id}/sign")
async def sign_document(
    document_id: int,
    file: UploadFile = File(...),
    password: str = Form(None),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    service = SigningService(db)
    await service.sign_document(document_id, file, current_user, password)

    return {"message": "Document signed successfully", "status": "signed"}

@router.get("/{document_id}/verify")
async def verify_document(
    document_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    service = SigningService(db)
    results = await service.verify_signature(document_id)

    return {
        "document_id": document_id,
        "signatures": results
    }