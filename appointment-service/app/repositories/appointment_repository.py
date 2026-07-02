import uuid
from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.appointment import Appointment
from app.schemas.appointment import AppointmentCreate


class AppointmentRepository:
    """Owns all SQL for the `appointments` table."""

    def __init__(self, db: AsyncSession):
        self.db = db

    async def create(self, data: AppointmentCreate, status: str = "pending") -> Appointment:
        appointment = Appointment(**data.model_dump(), status=status)
        self.db.add(appointment)
        await self.db.commit()
        await self.db.refresh(appointment)
        return appointment

    async def find_doctor_conflict(
        self, doctor_name: str, scheduled_at: datetime, exclude_patient_id: uuid.UUID | None = None
    ) -> Appointment | None:
        """A non-cancelled appointment already occupying this doctor's exact time slot."""
        query = select(Appointment).where(
            Appointment.status != "cancelled",
            Appointment.scheduled_at == scheduled_at,
            func.lower(Appointment.doctor_name) == doctor_name.strip().lower(),
        )
        if exclude_patient_id is not None:
            query = query.where(Appointment.patient_id != exclude_patient_id)
        result = await self.db.execute(query)
        return result.scalars().first()

    async def find_patient_conflict(
        self, patient_id: uuid.UUID, scheduled_at: datetime
    ) -> Appointment | None:
        """A non-cancelled appointment this patient already has at the exact same time."""
        query = select(Appointment).where(
            Appointment.status != "cancelled",
            Appointment.scheduled_at == scheduled_at,
            Appointment.patient_id == patient_id,
        )
        result = await self.db.execute(query)
        return result.scalars().first()

    async def get_by_id(self, appointment_id: uuid.UUID) -> Appointment | None:
        result = await self.db.execute(select(Appointment).where(Appointment.id == appointment_id))
        return result.scalar_one_or_none()

    async def list(
        self,
        patient_id: uuid.UUID | None = None,
        status: str | None = None,
        skip: int = 0,
        limit: int = 20,
    ) -> list[Appointment]:
        query = select(Appointment)
        if patient_id:
            query = query.where(Appointment.patient_id == patient_id)
        if status:
            query = query.where(Appointment.status == status)
        query = query.offset(skip).limit(limit).order_by(Appointment.scheduled_at.desc())
        result = await self.db.execute(query)
        return list(result.scalars().all())

    async def set_status(self, appointment: Appointment, status: str) -> Appointment:
        appointment.status = status
        await self.db.commit()
        await self.db.refresh(appointment)
        return appointment
