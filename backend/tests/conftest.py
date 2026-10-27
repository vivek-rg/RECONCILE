import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient

import app.models.enterprise
from app.db.base import Base
from app.db.session import sync_engine
from app.main import app as fastapi_app
from seed.seed_synthetic import seed_synthetic_data
from seed.seed_real_suppliers import load_real_suppliers
from seed.seed_enterprise_demo import seed_enterprise_data
from seed.seed_phase1_component_sourcing import seed_phase1_sourcing_data
from seed.seed_phase2_marketplace import seed_phase2_marketplace
from app.db.session import SessionLocal


@pytest.fixture(scope="session", autouse=True)
def setup_test_database():
    """Ensure database is seeded before running test suite."""
    import app.models
    import app.models.enterprise
    import app.models.disruption_alert
    from sqlalchemy import text

    Base.metadata.create_all(bind=sync_engine, checkfirst=True)
    is_sqlite = "sqlite" in str(sync_engine.url)
    if is_sqlite:
        seed_synthetic_data()
        load_real_suppliers()
        db = SessionLocal()
        try:
            seed_enterprise_data(db)
            seed_phase1_sourcing_data()
            seed_phase2_marketplace()
        finally:
            db.close()
    else:
        with sync_engine.connect() as conn:
            cnt = conn.execute(text("SELECT COUNT(*) FROM suppliers")).scalar() or 0
        if cnt == 0:
            seed_synthetic_data()
            load_real_suppliers()


@pytest_asyncio.fixture
async def async_client():
    transport = ASGITransport(app=fastapi_app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        yield client
