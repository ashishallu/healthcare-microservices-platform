import pytest

pytestmark = pytest.mark.asyncio


async def test_register_and_login(client):
    resp = await client.post("/auth/register", json={"username": "alice", "password": "secretpw"})
    assert resp.status_code == 201
    assert "access_token" in resp.json()

    resp = await client.post("/auth/token", data={"username": "alice", "password": "secretpw"})
    assert resp.status_code == 200


async def test_create_patient(client, auth_headers):
    payload = {
        "full_name": "Jane Doe",
        "date_of_birth": "1990-05-14",
        "email": "jane.doe@example.com",
        "phone": "555-0100",
    }
    resp = await client.post("/patients", json=payload, headers=auth_headers)
    assert resp.status_code == 201
    body = resp.json()
    assert body["full_name"] == "Jane Doe"
    assert "id" in body


async def test_create_patient_requires_auth(client):
    payload = {
        "full_name": "No Auth",
        "date_of_birth": "1990-05-14",
        "email": "noauth@example.com",
    }
    resp = await client.post("/patients", json=payload)
    assert resp.status_code == 401


async def test_duplicate_email_rejected(client, auth_headers):
    payload = {
        "full_name": "Jane Doe",
        "date_of_birth": "1990-05-14",
        "email": "dup@example.com",
    }
    first = await client.post("/patients", json=payload, headers=auth_headers)
    assert first.status_code == 201
    second = await client.post("/patients", json=payload, headers=auth_headers)
    assert second.status_code == 409


async def test_get_patient(client, auth_headers):
    payload = {
        "full_name": "Bob Smith",
        "date_of_birth": "1985-01-01",
        "email": "bob@example.com",
    }
    created = await client.post("/patients", json=payload, headers=auth_headers)
    patient_id = created.json()["id"]

    resp = await client.get(f"/patients/{patient_id}", headers=auth_headers)
    assert resp.status_code == 200
    assert resp.json()["email"] == "bob@example.com"


async def test_get_nonexistent_patient_returns_404(client, auth_headers):
    fake_id = "00000000-0000-0000-0000-000000000000"
    resp = await client.get(f"/patients/{fake_id}", headers=auth_headers)
    assert resp.status_code == 404


async def test_exists_endpoint_no_auth_required(client, auth_headers):
    payload = {
        "full_name": "Exists Check",
        "date_of_birth": "2000-01-01",
        "email": "exists@example.com",
    }
    created = await client.post("/patients", json=payload, headers=auth_headers)
    patient_id = created.json()["id"]

    # No auth headers passed here on purpose
    resp = await client.get(f"/patients/{patient_id}/exists")
    assert resp.status_code == 200
    assert resp.json() == {"exists": True}

    fake_id = "00000000-0000-0000-0000-000000000000"
    resp2 = await client.get(f"/patients/{fake_id}/exists")
    assert resp2.json() == {"exists": False}
