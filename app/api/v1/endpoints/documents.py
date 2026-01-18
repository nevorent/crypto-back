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

@router.get("/", response_model=List[dict])
async def read_documents(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    from sqlalchemy.future import select
    from app.models.document import Document

    result = await db.execute(select(Document).where(Document.owner_id == current_user.id))
    docs = result.scalars().all()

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
    from app.models.document import Document

    doc = await db.get(Document, document_id)
    if not doc:
        return {"error": "Document not found"}
    if doc.owner_id != current_user.id:
        return {"error": "Not authorized to delete this document"}
    
    await db.delete(doc)
    await db.commit()
    return {"message": "Document deleted successfully"}

@router.get("/{document_id}/download")
async def download_document(
    document_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    from app.models.document import Document
    from app.models.message import Message
    from sqlalchemy.future import select

    doc = await db.get(Document, document_id)

    if not doc:
        return Response(status_code=404)

    # Check if Owner
    is_owner = (doc.owner_id == current_user.id)

    #Check if Receiver
    query = select(Message).where(
        Message.document_id == document_id,
        Message.receiver_id == current_user.id
    )
    result = await db.execute(query)
    is_receiver = result.scalars().first() is not None

    if not is_owner and not is_receiver:
        return Response(status_code=403, content="Access Denied")

    return Response(content=doc.content, media_type=doc.mime_type)