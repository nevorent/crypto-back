from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker

from app.core.config import settings


# Create Async Engine
engine = create_async_engine(settings.SQLALCHEMY_DATABASE_URI, echo=True)

# Create Session Factory
AsyncSessionLocal = sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

# Dependency for API endpoints
async def get_db():
    async with AsyncSessionLocal() as session:
        yield session