from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.database import Base, engine
from app.routers import auth, patients


@asynccontextmanager
async def lifespan(app: FastAPI):
    # For a resume/portfolio project, create_all on startup is fine.
    # In a real production service you'd rely on Alembic migrations only
    # (see alembic/ folder) and drop this.
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield


app = FastAPI(
    title="Patient Records Service",
    description="Owns patient data. Exposes a lightweight /exists check for the Appointment Service.",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(auth.router)
app.include_router(patients.router)


@app.get("/health", tags=["health"])
async def health():
    return {"status": "ok", "service": "patient-records-service"}
