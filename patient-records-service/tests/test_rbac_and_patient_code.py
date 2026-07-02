import pytest

pytestmark = pytest.mark.asyncio


async def test_staff_cannot_create_patient(client, staff_headers):
    payload = {
        "full_name": "Blocked Patient",
        "date_of_birth": "1990-05-14",
        "email": "blocked@example.com",
    }
    resp = await client.post("/patients", json=payload, headers=staff_headers)
    assert resp.status_code == 403


async def test_staff_can_list_patients(client, staff_headers, auth_headers):
    # Seed one patient as admin, then confirm staff can read it back.
    payload = {
        "full_name": "Readable Patient",
        "date_of_birth": "1990-05-14",
        "email": "readable@example.com",
    }
    await client.post("/patients", json=payload, headers=auth_headers)

    resp = await client.get("/patients", headers=staff_headers)
    assert resp.status_code == 200
    assert len(resp.json()) == 1


async def test_staff_cannot_update_patient(client, staff_headers, auth_headers):
    payload = {
        "full_name": "Original Name",
        "date_of_birth": "1990-05-14",
        "email": "original@example.com",
    }
    created = await client.post("/patients", json=payload, headers=auth_headers)
    patient_id = created.json()["id"]

    resp = await client.put(
        f"/patients/{patient_id}", json={"full_name": "Hacked Name"}, headers=staff_headers
    )
    assert resp.status_code == 403


async def test_admin_can_update_patient(client, auth_headers):
    payload = {
        "full_name": "Original Name",
        "date_of_birth": "1990-05-14",
        "email": "original2@example.com",
    }
    created = await client.post("/patients", json=payload, headers=auth_headers)
    patient_id = created.json()["id"]

    resp = await client.put(
        f"/patients/{patient_id}", json={"full_name": "Updated Name"}, headers=auth_headers
    )
    assert resp.status_code == 200
    assert resp.json()["full_name"] == "Updated Name"


async def test_patient_code_is_clean_and_sequential(client, auth_headers):
    payload_a = {"full_name": "Patient A", "date_of_birth": "1990-01-01", "email": "a@example.com"}
    payload_b = {"full_name": "Patient B", "date_of_birth": "1990-01-01", "email": "b@example.com"}

    resp_a = await client.post("/patients", json=payload_a, headers=auth_headers)
    resp_b = await client.post("/patients", json=payload_b, headers=auth_headers)

    code_a = resp_a.json()["patient_code"]
    code_b = resp_b.json()["patient_code"]

    assert code_a.startswith("PT-")
    assert code_b.startswith("PT-")
    # Sequential and strictly increasing, unlike a raw UUID.
    assert int(code_b.split("-")[1]) == int(code_a.split("-")[1]) + 1
