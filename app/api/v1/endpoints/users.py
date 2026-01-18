from typing import List, Any
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.api import deps
from app.services.user_service import UserService
from app.schemas.user import UserBasicInfo, UserOut
from app.models.user import User
from pydantic import BaseModel

class PKIOptions(BaseModel):
    key_size: int = 2048
    public_exponent: int = 65537

router = APIRouter()

@router.get("/", response_model=List[UserBasicInfo])
async def list_all_users(
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    service = UserService(db)
    return await service.list_users(current_user.id)

@router.get("/me", response_model=UserOut)
async def read_users_me(
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    return current_user

@router.post("/me/pki/regenerate")
async def regenerate_pki(
    options: PKIOptions,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    from app.services.certificate_service import CertificateService

    cert_service = CertificateService(db)

    try:
        pki_data = await cert_service.create_identity_for_user(current_user, key_size=options.key_size, public_exponent=options.public_exponent)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    return pki_data