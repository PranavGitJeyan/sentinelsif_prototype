import os
import sys
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base

# Add current and parent directory to sys.path for seamless resolution
BACKEND_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(BACKEND_DIR)
for p in [BACKEND_DIR, PROJECT_ROOT]:
    if p not in sys.path:
        sys.path.insert(0, p)

# Read DATABASE_URL from environment
DATABASE_URL = os.getenv("DATABASE_URL")

# Provide seamless async SQLite fallback if no PostgreSQL DATABASE_URL is configured
if not DATABASE_URL or not DATABASE_URL.strip():
    DATABASE_URL = "sqlite+aiosqlite:///./sentinelsif.db"
elif DATABASE_URL.startswith("postgresql://") and not DATABASE_URL.startswith("postgresql+asyncpg://"):
    DATABASE_URL = DATABASE_URL.replace("postgresql://", "postgresql+asyncpg://", 1)
elif DATABASE_URL.startswith("postgres://") and not DATABASE_URL.startswith("postgresql+asyncpg://"):
    DATABASE_URL = DATABASE_URL.replace("postgres://", "postgresql+asyncpg://", 1)

# Configure async engine
connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}

engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    future=True,
    connect_args=connect_args
)

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False
)

Base = declarative_base()

# Sync Base into sys.modules to prevent duplicate declarative metadata instances
if "database" in sys.modules:
    sys.modules["database"].Base = Base
if "backend.database" in sys.modules:
    sys.modules["backend.database"].Base = Base

async def get_db():
    """FastAPI async dependency yielding database session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()

async def init_db():
    """Initializes database schema and automatically creates all tables."""
    try:
        from models import Base as ModelBase
    except ImportError:
        from backend.models import Base as ModelBase
    
    target_base = ModelBase if ModelBase.metadata.tables else Base
    async with engine.begin() as conn:
        await conn.run_sync(target_base.metadata.create_all)
