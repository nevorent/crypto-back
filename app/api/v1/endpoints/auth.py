from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Any

from app.api import deps
from app.db.session import get_db
from app.models.user import User
from app.schemas.pki import PKIOptions, PKIResponse
from app.schemas.user import UserCreate, UserOut
from app.schemas.token import Token
from app.services.user_service import UserService
from app.services.certificate_service import CertificateService


router = APIRouter()

@router.post("/register", response_model=UserOut)
async def register(
    user_in: UserCreate,
    db: AsyncSession = Depends(get_db)
) -> Any:
    service = UserService(db)
    try:
        return await service.register_user(user_in)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/login", response_model=Token)
async def login(
    db: AsyncSession = Depends(get_db),
    form_data: OAuth2PasswordRequestForm = Depends()
) -> Any:
    service = UserService(db)
    try:
        return await service.authenticate(email=form_data.username, password=form_data.password)
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=str(e),
            headers={"WWW-Authenticate": "Bearer"},
        )    


@router.post("/pki/regenerate", response_model=PKIResponse)
async def regenerate_pki(
    options: PKIOptions,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    cert_service = CertificateService(db)
    try:
        return await cert_service.create_identity_for_user(current_user, key_size=options.key_size, public_exponent=options.public_exponent, key_password=options.key_password)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))