from typing import List, Any
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.api import deps
from app.services.user_service import UserService
from app.schemas.user import UserBasicInfo, UserOut
from app.models.user import User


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