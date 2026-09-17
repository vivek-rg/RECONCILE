import asyncio
from app.core.database import engine, Base
import app.models  # Ensure all models are registered with Base.metadata


async def init_database():
    """Create all database tables asynchronously."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    print("Database tables initialized successfully.")


async def reset_database():
    """Drop and recreate all database tables."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    print("Database reset successfully.")


if __name__ == "__main__":
    asyncio.run(init_database())
