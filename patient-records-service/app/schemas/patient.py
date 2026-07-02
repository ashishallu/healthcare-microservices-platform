import uuid
from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, EmailStr, computed_field


class PatientBase(BaseModel):
    full_name: str
    date_of_birth: date
    email: EmailStr
    phone: str | None = None
    medical_notes: str | None = None


class PatientCreate(PatientBase):
    pass


class PatientUpdate(BaseModel):
    full_name: str | None = None
    phone: str | None = None
    medical_notes: str | None = None


class PatientOut(PatientBase):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    patient_number: int
    created_at: datetime
    updated_at: datetime

    @computed_field
    @property
    def patient_code(self) -> str:
        """Clean, human-readable ID for display, e.g. 'PT-001001'."""
        return f"PT-{self.patient_number:06d}"


class PatientExists(BaseModel):
    exists: bool
