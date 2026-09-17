"""Base pytest configuration and fixtures"""
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from app.main import app
from app.core.seed import seed_database


@pytest_asyncio.fixture(scope="session", autouse=True)
async def setup_test_database():
    """Ensure database is seeded before running tests."""
    await seed_database()


@pytest_asyncio.fixture
async def async_client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
