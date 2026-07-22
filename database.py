"""
database.py
Sets up the async SQLAlchemy engine and session for PostgreSQL.
"""

from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base

from app.config import settings

# Async engine — talks to PostgreSQL via asyncpg
engine = create_async_engine(settings.DATABASE_URL, echo=False, future=True)

# Session factory
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

# Base class for all ORM models
Base = declarative_base()


async def get_db():
    """
    FastAPI dependency — yields a database session per request
    and closes it automatically when the request is done.
    """
    async with AsyncSessionLocal() as session:
        yield session


async def init_db():
    """
    Creates all tables defined in models.py if they don't already exist.
    Called once when the app starts up.
    """
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
