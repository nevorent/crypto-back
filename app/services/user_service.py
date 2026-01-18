from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.user_repository import UserRepository
from app.services.certificate_service import CertificateService
from app.schemas.user import UserCreate
from app.core.security import get_password_hash, verify_password

class UserService:
    def __init__(self, db: AsyncSession):
        self.repo = UserRepository(db)
        self.cert_service = CertificateService(db)

    async def register_user(self, user_in: UserCreate):
        # Check if user exists
        if await self.repo.get_by_email(user_in.email):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already registered."
            )
        
        if await self.repo.get_by_username(user_in.username):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username already taken."
            )
        
        # Hash password
        hashed_pw = get_password_hash(user_in.password)

        # Save to DB
        user = await self.repo.create(user_in, hashed_pw)

        # Generate PKI Identity
        pki_data = await self.cert_service.create_identity_for_user(user, key_password=user_in.password)

        user.pki_identity = pki_data

        return user
    
    async def authenticate(self, email: str, password: str):
        user = await self.repo.get_by_email(email)
        if not user:
            return None
        if not verify_password(password, user.hashed_password):
            return None
        return user
    
    async def list_users(self, current_user_id: int):
        return await self.repo.get_all_users(current_user_id)