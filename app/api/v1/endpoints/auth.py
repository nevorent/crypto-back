from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Any

from app.api import deps
from app.db.session import get_db
from app.models.user import User
from app.schemas.user import UserCreate, UserOut
from app.schemas.token import Token
from app.services.user_service import UserService
from app.core.security import create_access_token

class PKIOptions(BaseModel):
    key_size: int = 2048
    public_exponent: int = 65537
    key_password: str = None

router = APIRouter()

@router.post("/register", response_model=UserOut)
async def register(
    user_in: UserCreate,
    db: AsyncSession = Depends(get_db)
):
    service = UserService(db)
    new_user = await service.register_user(user_in)
    return new_user

@router.post("/login", response_model=Token)
async def login(
    db: AsyncSession = Depends(get_db),
    form_data: OAuth2PasswordRequestForm = Depends()
) -> Any:
    service = UserService(db)
    user = await service.authenticate(email=form_data.username, password=form_data.password)

    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    access_token = create_access_token(subject=user.id)
    return {
        "access_token": access_token,
        "token_type": "Bearer"
    }

@router.post("/pki/regenerate")
async def regenerate_pki(
    options: PKIOptions,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(deps.get_current_user)
) -> Any:
    from app.services.certificate_service import CertificateService

    cert_service = CertificateService(db)

    try:
        pki_data = await cert_service.create_identity_for_user(current_user, key_size=options.key_size, public_exponent=options.public_exponent, key_password=options.key_password)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    return pki_data