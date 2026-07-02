from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import Base, engine
from app.routers import appointments, auth


@asynccontextmanager
async def lifespan(app: FastAPI):
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(
    title="Appointment Service",
    description="Books appointments. Validates patients via REST call to the Patient Records "
    "Service and publishes a confirmation event to Redis on successful booking.",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(auth.router)
app.include_router(appointments.router)


@app.get("/health", tags=["health"])
async def health():
    return {"status": "ok", "service": "appointment-service"}
