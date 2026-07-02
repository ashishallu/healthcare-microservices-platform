import uuid
from datetime import date, datetime

from sqlalchemy import Date, DateTime, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base, GUID


class Patient(Base):
    __tablename__ = "patients"

    id: Mapped[uuid.UUID] = mapped_column(
        GUID, primary_key=True, default=uuid.uuid4
    )
    # Internal, stable, globally-unique key used for foreign-key references
    # (e.g. Appointment.patient_id). Never shown to end users directly.
    patient_number: Mapped[int] = mapped_column(Integer, unique=True, nullable=False)
    # Human-facing identifier derived from patient_number, e.g. "PT-001001".
    # Short, sequential, and easy to read aloud or type — unlike the UUID.
    # Assigned by PatientRepository.create() (see there for how it stays
    # portable across SQLite-in-tests and Postgres-in-production).
    full_name: Mapped[str] = mapped_column(String(120), nullable=False)
    date_of_birth: Mapped[date] = mapped_column(Date, nullable=False)
    email: Mapped[str] = mapped_column(String(120), unique=True, nullable=False, index=True)
    phone: Mapped[str | None] = mapped_column(String(20), nullable=True)
    medical_notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
