import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base

DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://radius_user:radius_pass@postgres:5432/radius")

# Create async engine for high concurrency
engine = create_async_engine(DATABASE_URL, echo=False)

# Session factory
AsyncSessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

# Model base
Base = declarative_base()

# FastAPI database dependency
async def get_db():
    async with AsyncSessionLocal() as session:
        yield session
