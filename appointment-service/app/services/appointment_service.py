import uuid

from app.models.appointment import Appointment
from app.repositories.appointment_repository import AppointmentRepository
from app.schemas.appointment import AppointmentCreate
from app.services.exceptions import (
    AppointmentNotFoundError,
    DoctorDoubleBookedError,
    PatientDoubleBookedError,
    PatientNotFoundForBookingError,
)
from app.services.notification_publisher import NotificationPublisher
from app.services.patient_client import PatientServiceClient


class AppointmentService:
    """
    Orchestrates booking:
      1. sync REST check against the Patient Records Service (must succeed
         before we're willing to write a row — this is the case where we
         genuinely need an immediate answer to proceed)
      2. double-booking guard: the same doctor can't be double-booked at
         the same instant, and the same patient can't be in two places
         at once either
      3. write the appointment as 'confirmed'
      4. publish an async event so a notification can go out without the
         caller waiting on it
    """

    def __init__(
        self,
        repo: AppointmentRepository,
        patient_client: PatientServiceClient,
        publisher: NotificationPublisher,
    ):
        self.repo = repo
        self.patient_client = patient_client
        self.publisher = publisher

    async def book_appointment(self, data: AppointmentCreate) -> Appointment:
        # PatientServiceUnavailableError is intentionally left to bubble up
        # to the router uncaught here -> it becomes a 503, not a silent success.
        exists = await self.patient_client.patient_exists(data.patient_id)
        if not exists:
            raise PatientNotFoundForBookingError(data.patient_id)

        doctor_conflict = await self.repo.find_doctor_conflict(data.doctor_name, data.scheduled_at)
        if doctor_conflict is not None:
            raise DoctorDoubleBookedError(data.doctor_name, data.scheduled_at)

        patient_conflict = await self.repo.find_patient_conflict(data.patient_id, data.scheduled_at)
        if patient_conflict is not None:
            raise PatientDoubleBookedError(data.patient_id, data.scheduled_at)

        appointment = await self.repo.create(data, status="confirmed")

        # Fire-and-forget: booking has already succeeded from the caller's
        # point of view by the time this runs.
        await self.publisher.publish_appointment_confirmed(appointment.id, appointment.patient_id)

        return appointment

    async def get_appointment(self, appointment_id: uuid.UUID) -> Appointment:
        appointment = await self.repo.get_by_id(appointment_id)
        if not appointment:
            raise AppointmentNotFoundError(appointment_id)
        return appointment

    async def list_appointments(
        self, patient_id: uuid.UUID | None, status: str | None, skip: int, limit: int
    ) -> list[Appointment]:
        return await self.repo.list(patient_id=patient_id, status=status, skip=skip, limit=limit)

    async def cancel_appointment(self, appointment_id: uuid.UUID) -> Appointment:
        appointment = await self.get_appointment(appointment_id)
        return await self.repo.set_status(appointment, "cancelled")
