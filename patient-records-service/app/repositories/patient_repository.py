import uuid

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.patient import Patient
from app.schemas.patient import PatientCreate, PatientUpdate

PATIENT_NUMBER_START = 1000


class PatientRepository:
    """
    Owns all SQL for the `patients` table. Nothing above this layer
    (service, router) is allowed to touch the ORM/session directly —
    that separation is the whole point of the repository pattern.
    """

    def __init__(self, db: AsyncSession):
        self.db = db

    async def _next_patient_number(self) -> int:
        result = await self.db.execute(select(func.max(Patient.patient_number)))
        current_max = result.scalar_one_or_none()
        return (current_max or PATIENT_NUMBER_START) + 1

    async def create(self, patient_data: PatientCreate) -> Patient:
        # patient_number is assigned here (not by the DB) so the same code
        # path works identically against SQLite in tests and Postgres in
        # production. A short retry loop covers the rare case of two
        # concurrent creates picking the same next number.
        for _ in range(5):
            patient = Patient(**patient_data.model_dump(), patient_number=await self._next_patient_number())
            self.db.add(patient)
            try:
                await self.db.commit()
            except IntegrityError:
                await self.db.rollback()
                continue
            await self.db.refresh(patient)
            return patient
        raise RuntimeError("Could not assign a unique patient number after several attempts")

    async def get_by_id(self, patient_id: uuid.UUID) -> Patient | None:
        result = await self.db.execute(select(Patient).where(Patient.id == patient_id))
        return result.scalar_one_or_none()

    async def get_by_email(self, email: str) -> Patient | None:
        result = await self.db.execute(select(Patient).where(Patient.email == email))
        return result.scalar_one_or_none()

    async def exists(self, patient_id: uuid.UUID) -> bool:
        result = await self.db.execute(
            select(func.count()).select_from(Patient).where(Patient.id == patient_id)
        )
        return (result.scalar_one() or 0) > 0

    async def update(self, patient: Patient, data: PatientUpdate) -> Patient:
        updates = data.model_dump(exclude_unset=True)
        for field, value in updates.items():
            setattr(patient, field, value)
        await self.db.commit()
        await self.db.refresh(patient)
        return patient

    async def list(self, skip: int = 0, limit: int = 20, search: str | None = None) -> list[Patient]:
        query = select(Patient)
        if search:
            query = query.where(Patient.full_name.ilike(f"%{search}%"))
        query = query.offset(skip).limit(limit).order_by(Patient.created_at.desc())
        result = await self.db.execute(query)
        return list(result.scalars().all())
