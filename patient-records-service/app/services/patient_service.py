import uuid

from app.models.patient import Patient
from app.repositories.patient_repository import PatientRepository
from app.schemas.patient import PatientCreate, PatientUpdate
from app.services.exceptions import PatientAlreadyExistsError, PatientNotFoundError


class PatientService:
    """
    Business logic lives here — routers never see SQLAlchemy, and this
    class never sees a Request/Response. That's what makes it unit
    testable without spinning up FastAPI at all.
    """

    def __init__(self, repo: PatientRepository):
        self.repo = repo

    async def register_patient(self, data: PatientCreate) -> Patient:
        existing = await self.repo.get_by_email(data.email)
        if existing:
            raise PatientAlreadyExistsError(data.email)
        return await self.repo.create(data)

    async def get_patient(self, patient_id: uuid.UUID) -> Patient:
        patient = await self.repo.get_by_id(patient_id)
        if not patient:
            raise PatientNotFoundError(patient_id)
        return patient

    async def patient_exists(self, patient_id: uuid.UUID) -> bool:
        return await self.repo.exists(patient_id)

    async def update_patient(self, patient_id: uuid.UUID, data: PatientUpdate) -> Patient:
        patient = await self.get_patient(patient_id)
        return await self.repo.update(patient, data)

    async def list_patients(self, skip: int, limit: int, search: str | None) -> list[Patient]:
        return await self.repo.list(skip=skip, limit=limit, search=search)
