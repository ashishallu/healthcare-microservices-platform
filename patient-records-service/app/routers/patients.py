import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.auth.dependencies import get_current_user, require_role
from app.database import get_db
from app.repositories.patient_repository import PatientRepository
from app.schemas.patient import PatientCreate, PatientExists, PatientOut, PatientUpdate
from app.services.exceptions import PatientAlreadyExistsError, PatientNotFoundError
from app.services.patient_service import PatientService

router = APIRouter(prefix="/patients", tags=["patients"])


def get_service(db: AsyncSession = Depends(get_db)) -> PatientService:
    return PatientService(PatientRepository(db))


@router.post("", response_model=PatientOut, status_code=status.HTTP_201_CREATED)
async def create_patient(
    data: PatientCreate,
    service: PatientService = Depends(get_service),
    _user: dict = Depends(require_role("admin")),
):
    """Admin-only: staff accounts can view and book, but not create patient records."""
    try:
        return await service.register_patient(data)
    except PatientAlreadyExistsError as e:
        raise HTTPException(status.HTTP_409_CONFLICT, str(e))


@router.get("/{patient_id}/exists", response_model=PatientExists)
async def check_patient_exists(patient_id: uuid.UUID, service: PatientService = Depends(get_service)):
    """
    Deliberately NOT auth-protected: this is the lightweight endpoint the
    Appointment Service calls at booking time to validate a patient_id.
    It leaks no PII — just a boolean — so it's safe to expose service-to-service.
    """
    return PatientExists(exists=await service.patient_exists(patient_id))


@router.get("/{patient_id}", response_model=PatientOut)
async def get_patient(
    patient_id: uuid.UUID,
    service: PatientService = Depends(get_service),
    _user: dict = Depends(get_current_user),
):
    try:
        return await service.get_patient(patient_id)
    except PatientNotFoundError as e:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(e))


@router.put("/{patient_id}", response_model=PatientOut)
async def update_patient(
    patient_id: uuid.UUID,
    data: PatientUpdate,
    service: PatientService = Depends(get_service),
    _user: dict = Depends(require_role("admin")),
):
    """Admin-only: editing patient records is restricted, same as creating them."""
    try:
        return await service.update_patient(patient_id, data)
    except PatientNotFoundError as e:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(e))


@router.get("", response_model=list[PatientOut])
async def list_patients(
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    search: str | None = None,
    service: PatientService = Depends(get_service),
    _user: dict = Depends(get_current_user),
):
    return await service.list_patients(skip=skip, limit=limit, search=search)
