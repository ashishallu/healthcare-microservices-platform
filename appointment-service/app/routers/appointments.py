import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user, require_role
from app.database import get_db
from app.repositories.appointment_repository import AppointmentRepository
from app.schemas.appointment import AppointmentCreate, AppointmentOut
from app.services.appointment_service import AppointmentService
from app.services.exceptions import (
    AppointmentNotFoundError,
    DoctorDoubleBookedError,
    PatientDoubleBookedError,
    PatientNotFoundForBookingError,
    PatientServiceUnavailableError,
)
from app.services.notification_publisher import NotificationPublisher
from app.services.patient_client import PatientServiceClient

router = APIRouter(prefix="/appointments", tags=["appointments"])


def get_service(db: AsyncSession = Depends(get_db)) -> AppointmentService:
    return AppointmentService(
        repo=AppointmentRepository(db),
        patient_client=PatientServiceClient(),
        publisher=NotificationPublisher(),
    )


@router.post("", response_model=AppointmentOut, status_code=status.HTTP_201_CREATED)
async def book_appointment(
    data: AppointmentCreate,
    service: AppointmentService = Depends(get_service),
    _user: dict = Depends(get_current_user),
):
    try:
        return await service.book_appointment(data)
    except PatientNotFoundForBookingError as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, str(e))
    except PatientServiceUnavailableError as e:
        # Clean 503 rather than a silent success or an unhandled 500 —
        # this is the "what happens if Patient Records is down" case.
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(e))
    except (DoctorDoubleBookedError, PatientDoubleBookedError) as e:
        raise HTTPException(status.HTTP_409_CONFLICT, str(e))
    except IntegrityError:
        # Backstop for the rare race where two requests pass the proactive
        # check at the same instant — the DB's partial unique index is what
        # actually wins here.
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            "That slot was just taken by another booking. Please pick a different time.",
        )


@router.get("/{appointment_id}", response_model=AppointmentOut)
async def get_appointment(
    appointment_id: uuid.UUID,
    service: AppointmentService = Depends(get_service),
    _user: dict = Depends(get_current_user),
):
    try:
        return await service.get_appointment(appointment_id)
    except AppointmentNotFoundError as e:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(e))


@router.get("", response_model=list[AppointmentOut])
async def list_appointments(
    patient_id: uuid.UUID | None = None,
    status_filter: str | None = Query(None, alias="status"),
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    service: AppointmentService = Depends(get_service),
    _user: dict = Depends(get_current_user),
):
    return await service.list_appointments(patient_id=patient_id, status=status_filter, skip=skip, limit=limit)


@router.patch("/{appointment_id}/cancel", response_model=AppointmentOut)
async def cancel_appointment(
    appointment_id: uuid.UUID,
    service: AppointmentService = Depends(get_service),
    _user: dict = Depends(require_role("admin")),
):
    """Admin-only: cancelling an appointment is restricted, same as editing patient records."""
    try:
        return await service.cancel_appointment(appointment_id)
    except AppointmentNotFoundError as e:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(e))
