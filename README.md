# Healthcare Appointment & Records Microservices Platform

Two independent FastAPI services - **Patient Records** and **Appointments** - that talk to
each other over REST for synchronous validation, and over Redis pub/sub for asynchronous
notification. Each service owns its own PostgreSQL database. Everything runs with one
`docker compose up`.

## Architecture

```
┌─────────────────────┐         REST call            ┌──────────────────────────┐
│   Appointment API    │ ──────────────────────────▶│    Patient Records API    │
│   (port 8001)        │   "does patient X exist?"  │    (port 8000)             │
│                      │◀────────────────────────── │                            │
└──────────┬───────────┘         response            └─────────────┬──────────────┘
           │                                                        │
           │ publish "appointment.confirmed"                        │
           ▼                                                        ▼
      ┌─────────┐                                          ┌──────────────┐
      │  Redis   │                                          │ PostgreSQL    │
      │ pub/sub  │                                          │ (patients_db) │
      └─────────┘                                          └──────────────┘
           │
           ▼
   ┌────────────────────┐
   │ Notification worker │  (subscribes, logs confirmation)
   └────────────────────┘
           │
           ▼
      ┌──────────────┐
      │ PostgreSQL     │
      │ (appointments_db)
      └──────────────┘
```

**Design decisions worth knowing (and saying out loud in an interview):**

- **Two databases, not one shared DB.** Each service owns its schema; neither can break the
  other with a migration. `appointments.patient_id` is intentionally *not* a real foreign
  key - cross-database FKs aren't a thing in Postgres, and validity is enforced by calling
  the Patient Records API at booking time instead.
- **REST for the existence check, Redis for the confirmation.** Booking needs an immediate
  yes/no answer before it can proceed (sync). Sending a confirmation notification doesn't -
  the booking endpoint returns as soon as it publishes the event, without waiting for
  anything to consume it (async).
- **Repository pattern in both services.** Routers call a service, the service calls a
  repository, the repository owns all SQL. Routers never see SQLAlchemy; services never see
  a `Request`/`Response`. That's what makes the service layer unit-testable without
  spinning up FastAPI or a real database.
- **Failure is explicit.** If the Patient Records Service is unreachable when someone books,
  the Appointment Service returns a clean `503`, not a silent success or an unhandled `500`.

## Repo structure

```
healthcare-microservices/
├── docker-compose.yml
├── .env.example
├── init-multi-db.sh
│
├── patient-records-service/
│   ├── app/
│   │   ├── main.py, config.py, database.py
│   │   ├── models/patient.py, models/user.py
│   │   ├── schemas/, repositories/, services/, routers/, auth/
│   ├── alembic/            # migrations
│   ├── tests/
│   └── Dockerfile, requirements.txt
│
└── appointment-service/
    ├── app/
    │   ├── main.py, config.py, database.py
    │   ├── models/appointment.py, models/user.py
    │   ├── schemas/, repositories/, routers/, auth/
    │   └── services/
    │       ├── appointment_service.py
    │       ├── patient_client.py          # REST client → Patient Records API
    │       └── notification_publisher.py  # Redis publisher
    ├── notification_worker.py             # standalone Redis subscriber
    ├── alembic/
    ├── tests/
    └── Dockerfile, requirements.txt
```

## Running it

```bash
cp .env.example .env      # adjust SECRET_KEY etc. if you want
docker compose up --build
```

This brings up, in order: Postgres (with both `patients_db` and `appointments_db` created
by `init-multi-db.sh`), Redis, the Patient Records API on `:8000`, the Appointment API on
`:8001`, a standalone notification worker container that subscribes to Redis and logs
confirmations, and a **Streamlit UI** on `:8501`.

- Patient Records API docs: http://localhost:8000/docs
- Appointment API docs: http://localhost:8001/docs
- **Streamlit console (the actual UI): http://localhost:8501**

## Streamlit UI

`streamlit_app/` is a single-file Streamlit front-end that sits on top of both
services over plain REST - no backend code changes required. It covers staff
login/registration, a dashboard with KPIs and charts, a searchable patient
directory with a registration form, an appointment list with cancellation,
and a booking form that exercises the real Appointment → Patient Records
validation flow (including the `503` path if Patient Records is down).

It starts automatically with `docker compose up --build` above. To run it
standalone against services you're already running elsewhere:

```bash
cd streamlit_app
pip install -r requirements.txt
PATIENT_API_URL=http://localhost:8000 APPOINTMENT_API_URL=http://localhost:8001 \
  streamlit run app.py
```

See `streamlit_app/README.md` for deployment notes (e.g. Streamlit Community
Cloud, which requires the two FastAPI services to be publicly reachable).

## Roles: Staff vs Admin

Every account has a `role` of either `staff` or `admin`, set at registration
and embedded in the JWT the person receives at login. Both services enforce
it server-side on every request (not just in the UI):

| Action                          | Staff | Admin |
|----------------------------------|:-----:|:-----:|
| View patients / appointments     |  ✅   |  ✅   |
| Book an appointment              |  ✅   |  ✅   |
| Register a new patient           |  ❌   |  ✅   |
| Edit an existing patient         |  ❌   |  ✅   |
| Cancel an appointment            |  ❌   |  ✅   |

A staff token calling an admin-only endpoint gets a `403 Forbidden`, not a
silent no-op - try it directly against `/docs` on either service to see it.

## Double-booking protection

Booking an appointment checks, before writing anything:
- Is this **doctor** already confirmed for a different patient at that exact
  `scheduled_at`? → `409 Conflict`
- Does this **patient** already have a different appointment at that exact
  time? → `409 Conflict`

Cancelled appointments never block a new booking - cancelling a slot frees
it up immediately. Doctor-name matching is case/whitespace-insensitive
("Dr. Smith" and "dr. smith " collide).

This is enforced twice: once proactively in `AppointmentService` for a
readable error message, and again as a Postgres **partial unique index**
on `(doctor_name, scheduled_at)` and `(patient_id, scheduled_at)` (excluding
cancelled rows) as a race-condition-proof backstop - see
`appointment-service/app/models/appointment.py`.

## Patient IDs

Patients still have an internal UUID (used for foreign-key-style references
from appointments), but every patient also gets a short, sequential,
human-readable `patient_code` like `PT-001001`, assigned in registration
order. That's the ID shown throughout the Streamlit UI instead of the raw
UUID.

> **Note:** `patient_number`/`patient_code` is a new column. If you have an
> existing Postgres volume from before this change, `create_all` won't
> retroactively add it to an existing table - run `docker compose down -v`
> once to recreate the database, or add a proper Alembic migration if you
> need to preserve existing data.

## Example flow (curl)

```bash
# 1. Register a staff user and log in to the Patient Records Service
curl -X POST localhost:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username": "front_desk", "password": "changeme123"}'

TOKEN=$(curl -s -X POST localhost:8000/auth/token \
  -d "username=front_desk&password=changeme123" | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

# 2. Create a patient
PATIENT_ID=$(curl -s -X POST localhost:8000/patients \
  -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
  -d '{"full_name":"Jane Doe","date_of_birth":"1990-05-14","email":"jane@example.com"}' \
  | python3 -c "import sys,json; print(json.load(sys.stdin)['id'])")

# 3. Log in to the Appointment Service (separate user store, separate DB)
curl -X POST localhost:8001/auth/register \
  -H "Content-Type: application/json" \
  -d '{"username": "scheduler", "password": "changeme123"}'

APPT_TOKEN=$(curl -s -X POST localhost:8001/auth/token \
  -d "username=scheduler&password=changeme123" | python3 -c "import sys,json; print(json.load(sys.stdin)['access_token'])")

# 4. Book an appointment - this calls the Patient Records API under the hood
#    to validate PATIENT_ID, then publishes a confirmation event to Redis.
curl -X POST localhost:8001/appointments \
  -H "Authorization: Bearer $APPT_TOKEN" -H "Content-Type: application/json" \
  -d "{\"patient_id\":\"$PATIENT_ID\",\"doctor_name\":\"Dr. House\",\"scheduled_at\":\"2026-08-01T10:00:00Z\"}"

# Watch the notification-worker container's logs - you'll see:
#   Notify patient <PATIENT_ID>: appointment <id> confirmed
docker compose logs -f notification-worker
```

Try booking with a random UUID as `patient_id` - you'll get a `422` ("does not exist").
Stop the `patient-records-service` container and try again - you'll get a `503`
("Patient Records Service is unreachable") instead of a silent success.

## Running tests

Each service has its own isolated test suite that runs against an in-memory SQLite DB
(via `aiosqlite`) - no Docker or real Postgres required:

```bash
cd patient-records-service
pip install -r requirements-dev.txt
pytest -v

cd ../appointment-service
pip install -r requirements-dev.txt
pytest -v
```

The appointment-service tests fake out the Patient Records REST client and the Redis
publisher (see `tests/conftest.py`), so they verify booking logic - success, "patient not
found", and "patient service down → 503" - without needing the other service or Redis
running.

## Database migrations

Both services use Alembic. To generate and apply a migration for either service (with its
container/DB running, or `DATABASE_URL` pointed at a local Postgres):

```bash
cd patient-records-service   # or appointment-service
alembic revision --autogenerate -m "add some_column"
alembic upgrade head
```

(The apps also call `Base.metadata.create_all()` on startup for convenience in this
portfolio setup - in a real production service you'd rely on Alembic migrations only and
drop that call.)

## API endpoints

**Patient Records API** (`localhost:8000`)
```
POST   /auth/register           - create a staff user
POST   /auth/token              - login, returns JWT
POST   /patients                - create patient   (auth required)
GET    /patients/{id}           - get patient       (auth required)
GET    /patients/{id}/exists    - lightweight existence check (no auth - called by Appointment Service)
PUT    /patients/{id}           - update patient    (auth required)
GET    /patients                - list/search patients, paginated (auth required)
```

**Appointment Service** (`localhost:8001`)
```
POST   /auth/register           - create a staff user
POST   /auth/token              - login, returns JWT
POST   /appointments            - book appointment (validates via Patient API, publishes event)
GET    /appointments/{id}
GET    /appointments?patient_id=...&status=...
PATCH  /appointments/{id}/cancel
```

## Tech stack

| Layer | Choice |
|---|---|
| Language / framework | Python 3.11, FastAPI |
| Databases | PostgreSQL 16 - one instance, two databases (`patients_db`, `appointments_db`) |
| ORM | SQLAlchemy 2.0 (async) + Alembic |
| Async messaging | Redis 7 (pub/sub) |
| Auth | `python-jose` (JWT) + `passlib[bcrypt]` |
| Validation | Pydantic v2 |
| Containerization | Docker + Docker Compose |
| Testing | Pytest + `httpx.AsyncClient` + SQLite (aiosqlite) for isolated test runs |
