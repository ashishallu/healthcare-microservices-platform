import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app

# Tests run against an in-memory SQLite DB via aiosqlite so they're fast
# and don't require the real Postgres container to be up.
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest_asyncio.fixture
async def db_session():
    engine = create_async_engine(TEST_DATABASE_URL, connect_args={"check_same_thread": False}, poolclass=StaticPool)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    TestingSessionLocal = async_sessionmaker(bind=engine, expire_on_commit=False)

    async def override_get_db():
        async with TestingSessionLocal() as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    yield
    app.dependency_overrides.clear()
    await engine.dispose()


@pytest_asyncio.fixture
async def client(db_session):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest_asyncio.fixture
async def auth_headers(client):
    """Admin account — can create/update patients, same as before this fixture existed."""
    await client.post(
        "/auth/register", json={"username": "nurse_joy", "password": "pokemon123", "role": "admin"}
    )
    resp = await client.post(
        "/auth/token",
        data={"username": "nurse_joy", "password": "pokemon123"},
    )
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def staff_headers(client):
    """Staff account — can view/list but not create or update patients."""
    await client.post(
        "/auth/register", json={"username": "front_desk", "password": "pokemon123", "role": "staff"}
    )
    resp = await client.post(
        "/auth/token",
        data={"username": "front_desk", "password": "pokemon123"},
    )
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
