import uuid

import httpx

from app.config import settings
from app.services.exceptions import PatientServiceUnavailableError


class PatientServiceClient:
    """
    Thin synchronous-style REST client the Appointment Service uses to ask
    the Patient Records Service "does this patient exist?" before booking.

    This is the one place in the whole system where the two services talk
    to each other directly over HTTP — everything else (the confirmation
    notification) goes through Redis so the booking request never blocks
    on anything but this one validation call.
    """

    def __init__(self, base_url: str | None = None, timeout: float = 3.0):
        self.base_url = base_url or settings.PATIENT_SERVICE_URL
        self.timeout = timeout

    async def patient_exists(self, patient_id: uuid.UUID) -> bool:
        async with httpx.AsyncClient(timeout=self.timeout) as client:
            try:
                resp = await client.get(f"{self.base_url}/patients/{patient_id}/exists")
            except httpx.RequestError as exc:
                # Network failure, connection refused, timeout, DNS error, etc.
                # We deliberately do NOT let the booking silently succeed here —
                # surfacing this as a 503 to the caller is the "fail loudly,
                # don't fail silently" behavior called out in the design notes.
                raise PatientServiceUnavailableError() from exc

            if resp.status_code == 200:
                return resp.json().get("exists", False)

            # Any non-200 from a healthy-looking service we treat as "not found"
            # rather than a hard failure, since /exists is designed to always
            # return 200 with a boolean body.
            return False
