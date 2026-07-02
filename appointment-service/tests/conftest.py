import uuid
from unittest.mock import AsyncMock

import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.routers.appointments import get_service
from app.services.appointment_service import AppointmentService
from app.services.exceptions import PatientServiceUnavailableError
from app.repositories.appointment_repository import AppointmentRepository

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

# Fixed "known good" patient ids the fake PatientServiceClient will say exist.
KNOWN_PATIENT_ID = uuid.UUID("11111111-1111-1111-1111-111111111111")
KNOWN_PATIENT_ID_2 = uuid.UUID("44444444-4444-4444-4444-444444444444")
UNKNOWN_PATIENT_ID = uuid.UUID("22222222-2222-2222-2222-222222222222")
DOWN_SERVICE_PATIENT_ID = uuid.UUID("33333333-3333-3333-3333-333333333333")


class FakePatientServiceClient:
    """Stands in for a real HTTP call to the Patient Records Service in tests."""

    async def patient_exists(self, patient_id: uuid.UUID) -> bool:
        if patient_id == DOWN_SERVICE_PATIENT_ID:
            raise PatientServiceUnavailableError()
        return patient_id in (KNOWN_PATIENT_ID, KNOWN_PATIENT_ID_2)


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
    yield TestingSessionLocal
    app.dependency_overrides.clear()
    await engine.dispose()


@pytest_asyncio.fixture
async def client(db_session):
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest_asyncio.fixture(autouse=True)
async def override_appointment_service(db_session):
    async def dep():
        async with db_session() as session:
            yield AppointmentService(
                repo=AppointmentRepository(session),
                patient_client=FakePatientServiceClient(),
                publisher=AsyncMock(),
            )

    app.dependency_overrides[get_service] = dep
    yield
    app.dependency_overrides.pop(get_service, None)


@pytest_asyncio.fixture
async def auth_headers(client):
    """Admin account — can book and cancel, same as before this fixture existed."""
    await client.post(
        "/auth/register", json={"username": "front_desk", "password": "schedulepw", "role": "admin"}
    )
    resp = await client.post("/auth/token", data={"username": "front_desk", "password": "schedulepw"})
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}


@pytest_asyncio.fixture
async def staff_headers(client):
    """Staff account — can book but not cancel."""
    await client.post(
        "/auth/register", json={"username": "receptionist", "password": "schedulepw", "role": "staff"}
    )
    resp = await client.post("/auth/token", data={"username": "receptionist", "password": "schedulepw"})
    token = resp.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
