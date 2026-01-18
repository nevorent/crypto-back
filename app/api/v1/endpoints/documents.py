from fastapi import APIRouter, Depends, UploadFile, File, Form, Response
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Any, List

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
    key_password: str = Form(None),
    padding_mode: str = Form("PKCS1v15"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    service = SigningService(db)
    await service.sign_document(document_id, file, current_user, key_password, padding_mode)

    return {"message": "Document signed successfully", "status": "signed"}

@router.get("/{document_id}/verify/{sender_id}")
async def verify_document(
    document_id: int,
    sender_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    service = SigningService(db)
    return await service.verify_signature(document_id, sender_id)

@router.get("/", response_model=List[dict])
async def read_documents(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    service = DocumentService(db)
    docs = await service.get_user_documents(current_user.id)

    return [
        {
            "id": doc.id,
            "filename": doc.filename,
            "status": doc.status,
            "created_at": doc.created_at,
            "mime_type": doc.mime_type
        }
        for doc in docs
    ]

@router.delete("/{document_id}")
async def delete_document(
    document_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    service = DocumentService(db)
    return await service.delete_document(document_id, current_user.id)

@router.get("/{document_id}/download")
async def download_document(
    document_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    doc_service = DocumentService(db)

    doc = await doc_service.get_document_by_id(document_id)

    if not doc:
        return Response(status_code=404)

    is_eligible = await doc_service.is_user_eligible_for_download(current_user.id, doc)

    if not is_eligible:
        return Response(status_code=403, content="Access Denied")

    return Response(content=doc.content, media_type=doc.mime_type)