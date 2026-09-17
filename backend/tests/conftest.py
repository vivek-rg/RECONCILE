"""Base pytest configuration and fixtures for RECONCILE v3."""

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

from app.main import app
from seed.seed_synthetic import seed_synthetic_data


@pytest_asyncio.fixture(scope="session", autouse=True)
def setup_test_database():
    """Ensure database is seeded before running test suite."""
    seed_synthetic_data()


@pytest_asyncio.fixture
async def async_client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
