from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form, Response
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Any, List

from app.db.session import get_db
from app.api import deps
from app.schemas.document import DocumentInfoOut, DocumentOut
from app.services.document_service import DocumentService
from app.services.message_service import MessageService
from app.services.signing_service import SigningService
from app.models.user import User


router = APIRouter()

@router.post("/upload", response_model=DocumentInfoOut)
async def upload_document(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    service = DocumentService(db)
    return await service.upload_document(file, current_user)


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
    try:
        await service.sign_document(document_id, file, current_user, key_password, padding_mode)
        return {"message": "Document signed successfully", "status": "signed"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{document_id}/verify/{sender_id}")
async def verify_document(
    document_id: int,
    sender_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    service = SigningService(db)
    try:        
        return await service.verify_signature(document_id, sender_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/", response_model=List[DocumentOut])
async def read_documents(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    service = DocumentService(db)
    return await service.get_user_documents(current_user.id)
    

@router.delete("/{document_id}")
async def delete_document(
    document_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    service = DocumentService(db)
    try: 
        await service.delete_document(document_id, current_user.id)
        return {"message": "Document deleted successfully"}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{document_id}/download")
async def download_document(
    document_id: int,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    doc_service = DocumentService(db)
    msg_service = MessageService(db)
    doc = await doc_service.get_document_by_id(document_id)
    if not doc: 
        return Response(status_code=404)
    if not await doc_service.is_user_eligible_for_download(current_user.id, doc) and not await msg_service.is_user_receiver_of_document(current_user.id, document_id):
        return Response(status_code=403, content="Access Denied")
    return Response(content=await doc_service.get_document_content(document_id), media_type=doc.mime_type)