import pytest

from tests.conftest import KNOWN_PATIENT_ID, KNOWN_PATIENT_ID_2

pytestmark = pytest.mark.asyncio


async def test_doctor_cannot_be_double_booked(client, auth_headers):
    slot = "2026-08-05T10:00:00Z"
    first = await client.post(
        "/appointments",
        json={"patient_id": str(KNOWN_PATIENT_ID), "doctor_name": "Dr. Cuddy", "scheduled_at": slot},
        headers=auth_headers,
    )
    assert first.status_code == 201

    # Different patient, same doctor, same exact time -> conflict.
    second = await client.post(
        "/appointments",
        json={"patient_id": str(KNOWN_PATIENT_ID_2), "doctor_name": "Dr. Cuddy", "scheduled_at": slot},
        headers=auth_headers,
    )
    assert second.status_code == 409
    assert "Cuddy" in second.json()["detail"]


async def test_doctor_name_conflict_is_case_and_whitespace_insensitive(client, auth_headers):
    slot = "2026-08-06T10:00:00Z"
    await client.post(
        "/appointments",
        json={"patient_id": str(KNOWN_PATIENT_ID), "doctor_name": "Dr. Cuddy", "scheduled_at": slot},
        headers=auth_headers,
    )
    resp = await client.post(
        "/appointments",
        json={"patient_id": str(KNOWN_PATIENT_ID_2), "doctor_name": "  dr. cuddy  ", "scheduled_at": slot},
        headers=auth_headers,
    )
    assert resp.status_code == 409


async def test_patient_cannot_be_double_booked(client, auth_headers):
    slot = "2026-08-07T11:00:00Z"
    first = await client.post(
        "/appointments",
        json={"patient_id": str(KNOWN_PATIENT_ID), "doctor_name": "Dr. Cuddy", "scheduled_at": slot},
        headers=auth_headers,
    )
    assert first.status_code == 201

    # Same patient, different doctor, same exact time -> conflict.
    second = await client.post(
        "/appointments",
        json={"patient_id": str(KNOWN_PATIENT_ID), "doctor_name": "Dr. Chase", "scheduled_at": slot},
        headers=auth_headers,
    )
    assert second.status_code == 409


async def test_different_time_is_not_a_conflict(client, auth_headers):
    first = await client.post(
        "/appointments",
        json={
            "patient_id": str(KNOWN_PATIENT_ID),
            "doctor_name": "Dr. Cuddy",
            "scheduled_at": "2026-08-08T09:00:00Z",
        },
        headers=auth_headers,
    )
    second = await client.post(
        "/appointments",
        json={
            "patient_id": str(KNOWN_PATIENT_ID),
            "doctor_name": "Dr. Cuddy",
            "scheduled_at": "2026-08-08T09:30:00Z",
        },
        headers=auth_headers,
    )
    assert first.status_code == 201
    assert second.status_code == 201


async def test_cancelled_slot_can_be_rebooked(client, auth_headers):
    slot = "2026-08-09T09:00:00Z"
    created = await client.post(
        "/appointments",
        json={"patient_id": str(KNOWN_PATIENT_ID), "doctor_name": "Dr. Cuddy", "scheduled_at": slot},
        headers=auth_headers,
    )
    appointment_id = created.json()["id"]

    cancel = await client.patch(f"/appointments/{appointment_id}/cancel", headers=auth_headers)
    assert cancel.status_code == 200

    rebook = await client.post(
        "/appointments",
        json={"patient_id": str(KNOWN_PATIENT_ID_2), "doctor_name": "Dr. Cuddy", "scheduled_at": slot},
        headers=auth_headers,
    )
    assert rebook.status_code == 201


async def test_staff_can_book_but_not_cancel(client, staff_headers):
    payload = {
        "patient_id": str(KNOWN_PATIENT_ID),
        "doctor_name": "Dr. Park",
        "scheduled_at": "2026-08-10T10:00:00Z",
    }
    created = await client.post("/appointments", json=payload, headers=staff_headers)
    assert created.status_code == 201

    appointment_id = created.json()["id"]
    resp = await client.patch(f"/appointments/{appointment_id}/cancel", headers=staff_headers)
    assert resp.status_code == 403
