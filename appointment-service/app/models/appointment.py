import uuid
from datetime import datetime

from sqlalchemy import DateTime, Index, String, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base, GUID


class Appointment(Base):
    __tablename__ = "appointments"

    id: Mapped[uuid.UUID] = mapped_column(
        GUID, primary_key=True, default=uuid.uuid4
    )
    # Deliberately NOT a real foreign key: patient_id references a row that
    # lives in a completely different database (patients_db), owned by the
    # Patient Records Service. Cross-database FKs aren't possible in
    # Postgres and, more importantly, aren't a microservices pattern —
    # validity is enforced by calling the Patient Records API at booking
    # time (see services/patient_client.py), not by a DB constraint.
    patient_id: Mapped[uuid.UUID] = mapped_column(GUID, nullable=False, index=True)
    doctor_name: Mapped[str] = mapped_column(String(120), nullable=False)
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[str] = mapped_column(String(20), default="pending")  # pending / confirmed / cancelled
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    __table_args__ = (
        # These two partial unique indexes are the real guarantee against
        # double-booking — the AppointmentService checks proactively for a
        # friendly error message, but under concurrent requests it's these
        # DB-level constraints (Postgres only) that actually stop a clash
        # from ever being written. Cancelled rows are excluded so a freed
        # slot can be rebooked.
        Index(
            "uq_appointments_doctor_slot",
            func.lower(doctor_name),
            "scheduled_at",
            unique=True,
            postgresql_where=text("status != 'cancelled'"),
            sqlite_where=text("status != 'cancelled'"),
        ),
        Index(
            "uq_appointments_patient_slot",
            "patient_id",
            "scheduled_at",
            unique=True,
            postgresql_where=text("status != 'cancelled'"),
            sqlite_where=text("status != 'cancelled'"),
        ),
    )
