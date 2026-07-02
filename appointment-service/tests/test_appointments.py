import pytest

from tests.conftest import DOWN_SERVICE_PATIENT_ID, KNOWN_PATIENT_ID, UNKNOWN_PATIENT_ID

pytestmark = pytest.mark.asyncio


async def test_book_appointment_success(client, auth_headers):
    payload = {
        "patient_id": str(KNOWN_PATIENT_ID),
        "doctor_name": "Dr. House",
        "scheduled_at": "2026-08-01T10:00:00Z",
    }
    resp = await client.post("/appointments", json=payload, headers=auth_headers)
    assert resp.status_code == 201
    body = resp.json()
    assert body["status"] == "confirmed"
    assert body["doctor_name"] == "Dr. House"


async def test_book_appointment_requires_auth(client):
    payload = {
        "patient_id": str(KNOWN_PATIENT_ID),
        "doctor_name": "Dr. House",
        "scheduled_at": "2026-08-01T10:00:00Z",
    }
    resp = await client.post("/appointments", json=payload)
    assert resp.status_code == 401


async def test_book_appointment_for_nonexistent_patient_fails_cleanly(client, auth_headers):
    payload = {
        "patient_id": str(UNKNOWN_PATIENT_ID),
        "doctor_name": "Dr. House",
        "scheduled_at": "2026-08-01T10:00:00Z",
    }
    resp = await client.post("/appointments", json=payload, headers=auth_headers)
    assert resp.status_code == 422
    assert "does not exist" in resp.json()["detail"]


async def test_book_appointment_when_patient_service_down_returns_503(client, auth_headers):
    payload = {
        "patient_id": str(DOWN_SERVICE_PATIENT_ID),
        "doctor_name": "Dr. House",
        "scheduled_at": "2026-08-01T10:00:00Z",
    }
    resp = await client.post("/appointments", json=payload, headers=auth_headers)
    assert resp.status_code == 503


async def test_get_appointment(client, auth_headers):
    payload = {
        "patient_id": str(KNOWN_PATIENT_ID),
        "doctor_name": "Dr. Grey",
        "scheduled_at": "2026-09-01T09:00:00Z",
    }
    created = await client.post("/appointments", json=payload, headers=auth_headers)
    appointment_id = created.json()["id"]

    resp = await client.get(f"/appointments/{appointment_id}", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["doctor_name"] == "Dr. Grey"


async def test_get_nonexistent_appointment_returns_404(client, auth_headers):
    fake_id = "00000000-0000-0000-0000-000000000000"
    resp = await client.get(f"/appointments/{fake_id}", headers=auth_headers)
    assert resp.status_code == 404


async def test_cancel_appointment(client, auth_headers):
    payload = {
        "patient_id": str(KNOWN_PATIENT_ID),
        "doctor_name": "Dr. Wilson",
        "scheduled_at": "2026-10-01T09:00:00Z",
    }
    created = await client.post("/appointments", json=payload, headers=auth_headers)
    appointment_id = created.json()["id"]

    resp = await client.patch(f"/appointments/{appointment_id}/cancel", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["status"] == "cancelled"


async def test_list_appointments_filter_by_patient(client, auth_headers):
    payload = {
        "patient_id": str(KNOWN_PATIENT_ID),
        "doctor_name": "Dr. Foreman",
        "scheduled_at": "2026-11-01T09:00:00Z",
    }
    await client.post("/appointments", json=payload, headers=auth_headers)

    resp = await client.get(f"/appointments?patient_id={KNOWN_PATIENT_ID}", headers=auth_headers)
    assert resp.status_code == 200
    results = resp.json()
    assert len(results) >= 1
    assert all(r["patient_id"] == str(KNOWN_PATIENT_ID) for r in results)
