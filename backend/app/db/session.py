import os
import sys
from pathlib import Path
from typing import AsyncGenerator
from sqlalchemy import create_engine, text, event
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import NullPool

from app.config import settings

# Enforce Supabase as Single Source of Truth
_is_test_env = (
    os.environ.get("TESTING") == "True"
    or settings.APP_ENV == "test"
    or "pytest" in sys.modules
)

db_url = settings.DATABASE_URL
db_url_sync = settings.DATABASE_URL_SYNC

if not db_url or not db_url_sync:
    if _is_test_env:
        _default_db = (Path(__file__).resolve().parent.parent.parent.parent / "reconcile.db").resolve()
        db_url = db_url or f"sqlite+aiosqlite:///{_default_db}"
        db_url_sync = db_url_sync or f"sqlite:///{_default_db}"
    else:
        raise RuntimeError(
            "Supabase PostgreSQL connection string (DATABASE_URL / DATABASE_URL_SYNC) must be configured in environment. "
            "RECONCILE enforces Supabase as the authoritative single source of truth and does not silently fall back to local SQLite."
        )

sync_connect_args = {"timeout": 30} if "sqlite" in db_url_sync else {}
async_connect_args = {"timeout": 30} if "sqlite" in db_url else {}

# Async Engine for FastAPI Routes
async_engine = create_async_engine(
    db_url,
    echo=False,
    future=True,
    poolclass=NullPool,
    connect_args=async_connect_args,
)

AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

# Sync Engine for Migrations, Seeding and Offline Evaluation Scripts
sync_engine = create_engine(
    db_url_sync,
    echo=False,
    future=True,
    connect_args=sync_connect_args,
)

if "sqlite" in db_url_sync:
    @event.listens_for(sync_engine, "connect")
    def set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.execute("PRAGMA busy_timeout=30000")
        cursor.close()

SessionLocal = sessionmaker(
    bind=sync_engine,
    class_=Session,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)


async def get_async_db() -> AsyncGenerator[AsyncSession, None]:
    """Dependency that provides an async SQLAlchemy session."""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()


def get_sync_db():
    """Dependency that provides a sync SQLAlchemy session with guaranteed teardown."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


# Alias for dependency injection in async route handlers
get_db = get_async_db

