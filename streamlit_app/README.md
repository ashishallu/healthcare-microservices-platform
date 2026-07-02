# Healthcare Microservices Console (Streamlit UI)

A single, polished Streamlit front-end for the two FastAPI microservices
(**Patient Records** on `:8000` and **Appointments** on `:8001`). It talks to
them purely over REST — no changes to the backend services are required.

## Run locally

1. Start the backend services first:
   ```bash
   cd healthcare-microservices
   docker compose up --build
   ```
2. In a separate terminal, run the Streamlit app:
   ```bash
   cd streamlit_app
   pip install -r requirements.txt
   streamlit run app.py
   ```
3. Open the local URL Streamlit prints (usually `http://localhost:8501`),
   register a staff account from the sidebar, and log in.

## Configuration

The API base URLs can be overridden with environment variables, and are also
editable live from the sidebar:

| Variable              | Default                 |
|-----------------------|--------------------------|
| `PATIENT_API_URL`     | `http://localhost:8000` |
| `APPOINTMENT_API_URL` | `http://localhost:8001` |

## Deploying to Streamlit Community Cloud

Streamlit Cloud can only reach the backend if it is publicly reachable
(e.g. deployed on Render/Railway/Fly.io/EC2 with public URLs), since
`localhost` on your machine isn't visible to Streamlit's servers.

1. Push `app.py` and `requirements.txt` (this folder) to a GitHub repo.
2. Deploy your two FastAPI services somewhere public and note their URLs.
3. On [share.streamlit.io](https://share.streamlit.io), create a new app
   pointing at `app.py`, and set `PATIENT_API_URL` / `APPOINTMENT_API_URL`
   as Secrets/environment variables to your public service URLs.
4. Deploy — the UI will pick up those URLs automatically (they're also
   editable from inside the app itself if you need to change them later).

## What it covers

- **Login / Register** — staff auth against the Patient Records `/auth`
  endpoints, JWT stored for the session.
- **Dashboard** — KPI cards, appointment status breakdown chart, and an
  upcoming-appointments preview.
- **Patients** — searchable directory + a form to register new patients.
- **Appointments** — filterable list with one-click cancellation.
- **Book Appointment** — booking form that exercises the real
  Appointment → Patient Records validation flow, including the `503`
  path if Patient Records is down.
