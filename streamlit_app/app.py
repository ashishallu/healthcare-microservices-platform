"""
Healthcare Microservices Console
A single Streamlit front-end for the Patient Records + Appointment
FastAPI microservices. Talks to both services over plain REST.
"""

import base64
import json
import os
from datetime import date, datetime, time

import pandas as pd
import requests
import streamlit as st

# --------------------------------------------------------------------------
# Config
# --------------------------------------------------------------------------
st.set_page_config(
    page_title="Healthcare Microservices Console",
    page_icon="🩺",
    layout="wide",
    initial_sidebar_state="expanded",
)

PATIENT_API_DEFAULT = os.environ.get("PATIENT_API_URL", "http://localhost:8000")
APPOINTMENT_API_DEFAULT = os.environ.get("APPOINTMENT_API_URL", "http://localhost:8001")

# --------------------------------------------------------------------------
# Styling
# --------------------------------------------------------------------------
st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"]  { font-family: 'Inter', sans-serif; }

    :root {
        --teal: #0E7C7B;
        --teal-dark: #0A5F5E;
        --teal-light: #E6F5F4;
        --ink: #10231F;
        --muted: #5B6B68;
        --danger: #C4443B;
        --amber: #B7791F;
    }

    .stApp { background: #F7F9F8; }

    /* Force every piece of text in the main area to a visible, intentional
       color. This app ships its own light theme regardless of the
       visitor's OS/browser dark-mode setting or Streamlit's own theme. */
    section.main, section.main p, section.main span, section.main label,
    section.main div, section.main li, section.main h1, section.main h2,
    section.main h3, section.main h4, section.main .stMarkdown,
    section.main [data-testid="stWidgetLabel"] p,
    section.main [data-testid="stMetricLabel"],
    section.main [data-testid="stMetricValue"],
    section.main [data-testid="stCaptionContainer"] {
        color: var(--ink) !important;
    }
    section.main [data-testid="stCaptionContainer"] { color: var(--muted) !important; }

    /* Text inputs, textareas, selects, date/time/number pickers: white
       field, dark text, teal focus ring -- readable in any environment. */
    section.main input, section.main textarea,
    section.main [data-baseweb="select"] > div,
    section.main [data-baseweb="input"] {
        background-color: #FFFFFF !important;
        color: var(--ink) !important;
        border: 1px solid #D3DEDC !important;
        border-radius: 8px !important;
    }
    section.main input::placeholder, section.main textarea::placeholder {
        color: #8FA09D !important;
        opacity: 1 !important;
    }
    section.main [data-baseweb="select"] span { color: var(--ink) !important; }
    section.main input:focus, section.main textarea:focus {
        border-color: var(--teal) !important;
        box-shadow: 0 0 0 1px var(--teal) !important;
    }

    /* Dropdown menu options (rendered in a portal, not under section.main) */
    ul[data-testid="stSelectboxVirtualDropdown"] li,
    ul[data-testid="stSelectboxVirtualDropdown"] li div {
        color: var(--ink) !important;
        background-color: #FFFFFF !important;
    }

    /* Tabs */
    section.main button[data-baseweb="tab"] {
        color: var(--muted) !important;
        font-weight: 600;
    }
    section.main button[data-baseweb="tab"][aria-selected="true"] {
        color: var(--teal) !important;
    }

    /* Buttons that aren't the primary teal one (e.g. "Cancel") */
    section.main .stButton>button {
        color: var(--ink);
        background: #FFFFFF;
        border: 1px solid #D3DEDC !important;
    }
    section.main .stButton>button[kind="primary"] {
        color: #FFFFFF !important;
        border: none !important;
    }

    /* Alert boxes (info/warning/error/success) keep readable text */
    section.main [data-testid="stAlert"] p { color: inherit !important; }

    /* Hide default streamlit chrome we don't want */
    #MainMenu, footer { visibility: hidden; }

    /* Header banner */
    .app-header {
        background: linear-gradient(120deg, var(--teal) 0%, var(--teal-dark) 100%);
        padding: 28px 32px;
        border-radius: 16px;
        color: white;
        margin-bottom: 24px;
        box-shadow: 0 8px 24px rgba(14,124,123,0.18);
    }
    .app-header h1 {
        margin: 0;
        font-size: 1.65rem;
        font-weight: 800;
        letter-spacing: -0.02em;
    }
    .app-header p {
        margin: 6px 0 0 0;
        opacity: 0.92;
        font-size: 0.95rem;
    }

    /* Status pills */
    .pill {
        display: inline-flex;
        align-items: center;
        gap: 6px;
        padding: 4px 12px;
        border-radius: 999px;
        font-size: 0.78rem;
        font-weight: 600;
    }
    .pill-up { background: #E3F6EC; color: #1A7F4E; }
    .pill-down { background: #FBEAE8; color: var(--danger); }

    /* Card */
    .card {
        background: white;
        border-radius: 14px;
        padding: 20px 22px;
        border: 1px solid #E7EDEC;
        box-shadow: 0 1px 3px rgba(16,35,31,0.04);
    }

    /* Metric-ish KPI card */
    .kpi {
        background: white;
        border-radius: 14px;
        padding: 18px 20px;
        border: 1px solid #E7EDEC;
    }
    .kpi .value { font-size: 1.8rem; font-weight: 800; color: var(--ink); }
    .kpi .label { font-size: 0.82rem; color: var(--muted); font-weight: 500; margin-top: 2px;}

    /* Section title */
    .section-title {
        font-size: 1.05rem;
        font-weight: 700;
        color: var(--ink);
        margin: 4px 0 12px 0;
    }

    /* Status badges for appointments */
    .badge { padding: 3px 10px; border-radius: 999px; font-size: 0.75rem; font-weight: 700; }
    .badge-confirmed { background: #E3F6EC; color: #1A7F4E; }
    .badge-cancelled { background: #FBEAE8; color: var(--danger); }
    .badge-pending { background: #FDF3E3; color: var(--amber); }

    div[data-testid="stSidebar"] {
        background: #0F2A28;
    }
    div[data-testid="stSidebar"] * { color: #E7F3F1 !important; }
    div[data-testid="stSidebar"] input {
        color: var(--ink) !important;
    }

    .stButton>button {
        border-radius: 10px;
        font-weight: 600;
        border: none;
    }
    .stButton>button[kind="primary"] {
        background: var(--teal);
    }
    .stButton>button[kind="primary"]:hover {
        background: var(--teal-dark);
    }

    /* DataFrame tweak */
    div[data-testid="stDataFrame"] { border-radius: 12px; overflow: hidden; border: 1px solid #E7EDEC; }
    </style>
    """,
    unsafe_allow_html=True,
)

# --------------------------------------------------------------------------
# Session state
# --------------------------------------------------------------------------
defaults = {
    "patient_api": PATIENT_API_DEFAULT,
    "appointment_api": APPOINTMENT_API_DEFAULT,
    "token": None,
    "username": None,
    "role": None,
}
for k, v in defaults.items():
    st.session_state.setdefault(k, v)


def role_from_token(token):
    """
    Reads the 'role' claim out of the JWT payload for UI display/gating
    only (which form fields and buttons to show). This is NOT the
    security boundary — every service re-checks the role server-side on
    every request, so a tampered token still can't do anything.
    """
    try:
        payload_b64 = token.split(".")[1]
        padded = payload_b64 + "=" * (-len(payload_b64) % 4)
        payload = json.loads(base64.urlsafe_b64decode(padded))
        return payload.get("role", "staff")
    except Exception:  # noqa: BLE001
        return "staff"


def auth_headers():
    if st.session_state.token:
        return {"Authorization": f"Bearer {st.session_state.token}"}
    return {}


def api_call(method, base, path, **kwargs):
    """Thin wrapper around requests with consistent error handling."""
    url = f"{base.rstrip('/')}{path}"
    try:
        resp = requests.request(method, url, timeout=8, **kwargs)
        return resp, None
    except requests.exceptions.ConnectionError:
        return None, f"Could not reach {url}. Is the service running and reachable?"
    except requests.exceptions.Timeout:
        return None, f"Request to {url} timed out."
    except Exception as e:  # noqa: BLE001
        return None, str(e)


def check_health(base):
    resp, _ = api_call("GET", base, "/docs")
    return resp is not None and resp.status_code < 500


# --------------------------------------------------------------------------
# Sidebar - connection + auth
# --------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### 🩺 Console Settings")
    st.session_state.patient_api = st.text_input(
        "Patient Records API URL", value=st.session_state.patient_api
    )
    st.session_state.appointment_api = st.text_input(
        "Appointment API URL", value=st.session_state.appointment_api
    )

    st.markdown("---")
    st.markdown("### Service Status")
    p_up = check_health(st.session_state.patient_api)
    a_up = check_health(st.session_state.appointment_api)
    st.markdown(
        f'<span class="pill {"pill-up" if p_up else "pill-down"}">'
        f'{"🟢" if p_up else "🔴"} Patient Records</span>',
        unsafe_allow_html=True,
    )
    st.markdown(
        f'<span class="pill {"pill-up" if a_up else "pill-down"}">'
        f'{"🟢" if a_up else "🔴"} Appointments</span>',
        unsafe_allow_html=True,
    )
    if not (p_up and a_up):
        st.caption("⏳ Waiting for backend services to come up — retrying automatically…")
        # No extra dependency needed: a meta-refresh reloads the whole page
        # every few seconds until both services answer, so the person never
        # has to hit refresh manually while docker-compose is still starting.
        st.markdown('<meta http-equiv="refresh" content="4">', unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### 🔐 Staff Login")

    if st.session_state.token:
        role_label = "🛡️ Admin" if st.session_state.role == "admin" else "🧑‍💼 Staff"
        st.success(f"Signed in as **{st.session_state.username}**")
        st.caption(role_label)
        if st.button("Log out", use_container_width=True):
            st.session_state.token = None
            st.session_state.username = None
            st.session_state.role = None
            st.rerun()
    else:
        tab_login, tab_register = st.tabs(["Login", "Register"])

        with tab_login:
            with st.form("login_form"):
                lu = st.text_input("Username", key="login_user")
                lp = st.text_input("Password", type="password", key="login_pass")
                submitted = st.form_submit_button("Log in", use_container_width=True, type="primary")
            if submitted:
                resp, err = api_call(
                    "POST",
                    st.session_state.patient_api,
                    "/auth/token",
                    data={"username": lu, "password": lp},
                )
                if err:
                    st.error(err)
                elif resp.status_code == 200:
                    token = resp.json()["access_token"]
                    st.session_state.token = token
                    st.session_state.username = lu
                    st.session_state.role = role_from_token(token)
                    st.rerun()
                else:
                    st.error(resp.json().get("detail", "Login failed"))

        with tab_register:
            st.caption(
                "Choose **Admin** for a manager account that can add/edit patients "
                "and cancel appointments. Choose **Staff** for a front-desk account "
                "that can view records and book appointments only."
            )
            with st.form("register_form"):
                ru = st.text_input("Username", key="reg_user")
                rp = st.text_input("Password", type="password", key="reg_pass")
                rrole = st.selectbox("Role", ["staff", "admin"], key="reg_role")
                submitted_r = st.form_submit_button("Create account", use_container_width=True, type="primary")
            if submitted_r:
                resp, err = api_call(
                    "POST",
                    st.session_state.patient_api,
                    "/auth/register",
                    json={"username": ru, "password": rp, "role": rrole},
                )
                if err:
                    st.error(err)
                elif resp.status_code == 201:
                    token = resp.json()["access_token"]
                    st.session_state.token = token
                    st.session_state.username = ru
                    st.session_state.role = role_from_token(token)
                    st.rerun()
                else:
                    st.error(resp.json().get("detail", "Registration failed"))

# --------------------------------------------------------------------------
# Header
# --------------------------------------------------------------------------
st.markdown(
    """
    <div class="app-header">
        <h1>🩺 Healthcare Microservices Console</h1>
        <p>One clean interface over the Patient Records &amp; Appointment Booking services</p>
    </div>
    """,
    unsafe_allow_html=True,
)

if not st.session_state.token:
    st.info("👋 Log in or register from the sidebar to start managing patients and appointments.")
    st.stop()

PATIENT_API = st.session_state.patient_api
APPT_API = st.session_state.appointment_api

# --------------------------------------------------------------------------
# Tabs
# --------------------------------------------------------------------------
tab_dash, tab_patients, tab_appts, tab_book = st.tabs(
    ["📊 Dashboard", "🧑‍⚕️ Patients", "📅 Appointments", "➕ Book Appointment"]
)

# ---- Helper fetchers -------------------------------------------------
@st.cache_data(ttl=15, show_spinner=False)
def fetch_patients(base, token, search=None, limit=100):
    headers = {"Authorization": f"Bearer {token}"}
    params = {"limit": limit}
    if search:
        params["search"] = search
    r = requests.get(f"{base}/patients", headers=headers, params=params, timeout=8)
    r.raise_for_status()
    return r.json()


@st.cache_data(ttl=15, show_spinner=False)
def fetch_appointments(base, token, patient_id=None, status_filter=None, limit=100):
    headers = {"Authorization": f"Bearer {token}"}
    params = {"limit": limit}
    if patient_id:
        params["patient_id"] = patient_id
    if status_filter:
        params["status"] = status_filter
    r = requests.get(f"{base}/appointments", headers=headers, params=params, timeout=8)
    r.raise_for_status()
    return r.json()


def badge_for_status(s):
    s = (s or "").lower()
    cls = {"confirmed": "badge-confirmed", "cancelled": "badge-cancelled"}.get(s, "badge-pending")
    return f'<span class="badge {cls}">{s.title() or "Unknown"}</span>'


# --------------------------------------------------------------------------
# Dashboard tab
# --------------------------------------------------------------------------
with tab_dash:
    try:
        patients = fetch_patients(PATIENT_API, st.session_state.token, limit=100)
    except Exception as e:  # noqa: BLE001
        patients = []
        st.warning(f"Could not load patients: {e}")

    try:
        appts = fetch_appointments(APPT_API, st.session_state.token, limit=100)
    except Exception as e:  # noqa: BLE001
        appts = []
        st.warning(f"Could not load appointments: {e}")

    confirmed_n = sum(1 for a in appts if (a.get("status") or "").lower() == "confirmed")
    cancelled_n = sum(1 for a in appts if (a.get("status") or "").lower() == "cancelled")

    c1, c2, c3, c4 = st.columns(4)
    for col, val, label in [
        (c1, len(patients), "Total Patients"),
        (c2, len(appts), "Total Appointments"),
        (c3, confirmed_n, "Confirmed"),
        (c4, cancelled_n, "Cancelled"),
    ]:
        with col:
            st.markdown(
                f'<div class="kpi"><div class="value">{val}</div>'
                f'<div class="label">{label}</div></div>',
                unsafe_allow_html=True,
            )

    st.markdown("<br>", unsafe_allow_html=True)

    col_left, col_right = st.columns([1.3, 1])

    with col_left:
        st.markdown('<div class="section-title">Appointments by status</div>', unsafe_allow_html=True)
        if appts:
            df_appts = pd.DataFrame(appts)
            status_counts = df_appts["status"].fillna("unknown").str.title().value_counts()
            st.bar_chart(status_counts, color="#0E7C7B")
        else:
            st.caption("No appointment data yet.")

    with col_right:
        st.markdown('<div class="section-title">Upcoming appointments</div>', unsafe_allow_html=True)
        if appts:
            df_appts = pd.DataFrame(appts)
            df_appts["scheduled_at"] = pd.to_datetime(df_appts["scheduled_at"])
            now = pd.Timestamp.now(tz=df_appts["scheduled_at"].dt.tz)
            upcoming = df_appts[
                (df_appts["scheduled_at"] >= now)
                & (df_appts["status"].str.lower() == "confirmed")
            ]
            upcoming = upcoming.sort_values("scheduled_at").head(5)
            if upcoming.empty:
                st.caption("No upcoming confirmed appointments.")
            else:
                for _, row in upcoming.iterrows():
                    st.markdown(
                        f"""
                        <div class="card" style="margin-bottom:8px;">
                        <b>{row['doctor_name']}</b> &nbsp; {badge_for_status(row['status'])}<br>
                        <span style="color:#5B6B68;font-size:0.85rem;">
                        {row['scheduled_at'].strftime('%b %d, %Y &nbsp;·&nbsp; %I:%M %p')}
                        </span>
                        </div>
                        """,
                        unsafe_allow_html=True,
                    )
        else:
            st.caption("No appointment data yet.")

# --------------------------------------------------------------------------
# Patients tab
# --------------------------------------------------------------------------
with tab_patients:
    is_admin = st.session_state.role == "admin"
    left, right = st.columns([2, 1]) if is_admin else (st.container(), None)

    with left:
        st.markdown('<div class="section-title">Patient directory</div>', unsafe_allow_html=True)
        search = st.text_input("🔍 Search by name", placeholder="Type a name...", label_visibility="collapsed")
        try:
            patients = fetch_patients(PATIENT_API, st.session_state.token, search=search or None, limit=100)
        except Exception as e:  # noqa: BLE001
            patients = []
            st.error(f"Could not load patients: {e}")

        if patients:
            df = pd.DataFrame(patients)[["patient_code", "full_name", "date_of_birth", "email", "phone"]]
            df.columns = ["Patient ID", "Full Name", "Date of Birth", "Email", "Phone"]
            df["Date of Birth"] = pd.to_datetime(df["Date of Birth"]).dt.strftime("%b %d, %Y")
            st.dataframe(
                df,
                use_container_width=True,
                hide_index=True,
                height=420,
                column_config={
                    "Patient ID": st.column_config.TextColumn("Patient ID", width="small", pinned=True),
                    "Full Name": st.column_config.TextColumn("Full Name", width="medium"),
                    "Date of Birth": st.column_config.TextColumn("Date of Birth", width="small"),
                    "Email": st.column_config.TextColumn("Email", width="medium"),
                    "Phone": st.column_config.TextColumn("Phone", width="small"),
                },
            )
            st.caption(f"{len(df)} patient(s) shown, most recently registered first.")
        else:
            st.info(
                "No patients found. Add one from the panel on the right →"
                if is_admin
                else "No patients found yet. Ask an admin to register one."
            )

    if is_admin:
        with right:
            st.markdown('<div class="section-title">Register new patient</div>', unsafe_allow_html=True)
            with st.form("new_patient_form"):
                full_name = st.text_input("Full name")
                dob = st.date_input("Date of birth", value=date(1990, 1, 1), min_value=date(1900, 1, 1), max_value=date.today())
                email = st.text_input("Email")
                phone = st.text_input("Phone (optional)")
                notes = st.text_area("Medical notes (optional)", height=80)
                submitted = st.form_submit_button("Add patient", type="primary", use_container_width=True)

            if submitted:
                if not full_name or not email:
                    st.error("Full name and email are required.")
                else:
                    payload = {
                        "full_name": full_name,
                        "date_of_birth": dob.isoformat(),
                        "email": email,
                        "phone": phone or None,
                        "medical_notes": notes or None,
                    }
                    r = requests.post(
                        f"{PATIENT_API}/patients", json=payload, headers=auth_headers(), timeout=8
                    )
                    if r.status_code == 201:
                        code = r.json().get("patient_code", "")
                        st.success(f"Patient **{full_name}** registered as `{code}`.")
                        fetch_patients.clear()
                        st.rerun()
                    elif r.status_code == 403:
                        st.error("Your account doesn't have permission to register patients.")
                    else:
                        st.error(r.json().get("detail", "Could not register patient."))
    else:
        st.caption("🔒 Registering new patients is restricted to admin accounts.")

# --------------------------------------------------------------------------
# Appointments tab
# --------------------------------------------------------------------------
with tab_appts:
    is_admin = st.session_state.role == "admin"
    st.markdown('<div class="section-title">All appointments</div>', unsafe_allow_html=True)

    filt_col1, filt_col2, filt_col3 = st.columns([1, 1, 2])
    with filt_col1:
        status_filter = st.selectbox("Status", ["All", "confirmed", "cancelled", "pending"])
    with filt_col2:
        limit = st.number_input("Max rows", min_value=10, max_value=100, value=50, step=10)

    try:
        appts = fetch_appointments(
            APPT_API,
            st.session_state.token,
            status_filter=None if status_filter == "All" else status_filter,
            limit=int(limit),
        )
    except Exception as e:  # noqa: BLE001
        appts = []
        st.error(f"Could not load appointments: {e}")

    try:
        all_patients = fetch_patients(PATIENT_API, st.session_state.token, limit=100)
        patient_lookup = {p["id"]: f"{p['full_name']} ({p['patient_code']})" for p in all_patients}
    except Exception:  # noqa: BLE001
        patient_lookup = {}

    if appts:
        for a in appts:
            sched = datetime.fromisoformat(a["scheduled_at"].replace("Z", "+00:00"))
            c1, c2, c3, c4 = st.columns([2.2, 1.6, 1, 1])
            with c1:
                st.markdown(f"**{a['doctor_name']}**")
                st.caption(patient_lookup.get(a["patient_id"], f"Patient {a['patient_id'][:8]}…"))
            with c2:
                st.write(sched.strftime("%b %d, %Y · %I:%M %p"))
            with c3:
                st.markdown(badge_for_status(a["status"]), unsafe_allow_html=True)
            with c4:
                if a["status"].lower() != "cancelled" and is_admin:
                    if st.button("Cancel", key=f"cancel_{a['id']}"):
                        r = requests.patch(
                            f"{APPT_API}/appointments/{a['id']}/cancel",
                            headers=auth_headers(),
                            timeout=8,
                        )
                        if r.status_code == 200:
                            st.success("Appointment cancelled.")
                            fetch_appointments.clear()
                            st.rerun()
                        elif r.status_code == 403:
                            st.error("Your account doesn't have permission to cancel appointments.")
                        else:
                            st.error(r.json().get("detail", "Could not cancel."))
                elif a["status"].lower() != "cancelled":
                    st.caption("🔒 Admin only")
            st.divider()
    else:
        st.info("No appointments match this filter yet.")

# --------------------------------------------------------------------------
# Book Appointment tab
# --------------------------------------------------------------------------
with tab_book:
    st.markdown('<div class="section-title">Book a new appointment</div>', unsafe_allow_html=True)
    st.caption(
        "This calls the Appointment Service, which validates the patient against "
        "the Patient Records Service before confirming — the same flow the two "
        "microservices use behind the scenes."
    )

    try:
        patients = fetch_patients(PATIENT_API, st.session_state.token, limit=100)
    except Exception as e:  # noqa: BLE001
        patients = []
        st.error(f"Could not load patients: {e}")

    if not patients:
        st.warning("Register at least one patient first, in the Patients tab.")
    else:
        patient_labels = {f"{p['full_name']}  ·  {p['patient_code']}": p["id"] for p in patients}
        with st.form("book_form"):
            col1, col2 = st.columns(2)
            with col1:
                chosen = st.selectbox("Patient", list(patient_labels.keys()))
                doctor = st.text_input("Doctor name", placeholder="Dr. Jane Smith")
            with col2:
                appt_date = st.date_input("Date", min_value=date.today())
                appt_time = st.time_input("Time", value=time(9, 0))
            st.caption(
                "A doctor can't be double-booked at the same time, and a patient "
                "can't have two appointments at the same time either — both are "
                "checked automatically."
            )
            book_submitted = st.form_submit_button("Book appointment", type="primary", use_container_width=True)

        if book_submitted:
            if not doctor:
                st.error("Doctor name is required.")
            else:
                scheduled_at = datetime.combine(appt_date, appt_time).isoformat()
                payload = {
                    "patient_id": patient_labels[chosen],
                    "doctor_name": doctor,
                    "scheduled_at": scheduled_at,
                }
                r = requests.post(
                    f"{APPT_API}/appointments", json=payload, headers=auth_headers(), timeout=8
                )
                if r.status_code == 201:
                    st.success("Appointment booked and confirmation event published. ✅")
                    fetch_appointments.clear()
                    st.balloons()
                elif r.status_code == 503:
                    st.error("Patient Records Service is unreachable right now — booking was not confirmed.")
                elif r.status_code == 422:
                    st.error(r.json().get("detail", "That patient could not be validated."))
                elif r.status_code == 409:
                    st.error(f"⛔ {r.json().get('detail', 'That slot conflicts with an existing appointment.')}")
                else:
                    st.error(r.json().get("detail", "Could not book appointment."))
