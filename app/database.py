from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy import text
import os
from dotenv import load_dotenv

load_dotenv()

# Database URL
DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+asyncpg://postgres:postgres@localhost:5432/support_agent"
)

# Create async engine
engine = create_async_engine(
    DATABASE_URL,
    echo=True,
    future=True
)

# Create async session factory
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False
)

Base = declarative_base()

async def get_db():
    """Dependency for getting database sessions"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()

async def init_db():
    """Initialize database - create tables if they don't exist"""
    async with engine.begin() as conn:
        # Import all models to ensure they're registered
        from app.models import product, llm_config, mapping, user
        
        # Create all tables
        await conn.run_sync(Base.metadata.create_all)
        
        # Create database if it doesn't exist (PostgreSQL specific)
        # This is handled at the connection level, so we just ensure tables exist
        print("Database tables created/verified successfully")