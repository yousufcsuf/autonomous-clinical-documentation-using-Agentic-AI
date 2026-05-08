import os
import sqlite3
from datetime import datetime

import streamlit as st

# =========================
# PAGE CONFIG
# =========================
st.set_page_config(
    page_title="Clinical Research Lab",
    page_icon="🩺",
    layout="wide"
)

DB_PATH = "healthcare_app.db"
UPLOAD_FOLDER = "uploaded_audio"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# =========================
# DATABASE
# =========================
def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


conn = get_connection()


def init_database() -> None:
    schema = """
    CREATE TABLE IF NOT EXISTS healthcare_professional (
        healthcare_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        specialization TEXT,
        role TEXT,
        email TEXT NOT NULL UNIQUE,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS patient (
        patient_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        dob TEXT,
        gender TEXT CHECK (gender IN ('Male', 'Female', 'Other', 'Prefer not to say')),
        contact_info TEXT,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
    );

    CREATE TABLE IF NOT EXISTS encounter (
        encounter_id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id INTEGER NOT NULL,
        healthcare_id INTEGER NOT NULL,
        encounter_date TEXT NOT NULL,
        reason TEXT,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (patient_id) REFERENCES patient(patient_id) ON DELETE CASCADE,
        FOREIGN KEY (healthcare_id) REFERENCES healthcare_professional(healthcare_id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS clinical_note (
        note_id INTEGER PRIMARY KEY AUTOINCREMENT,
        patient_id INTEGER NOT NULL,
        healthcare_id INTEGER NOT NULL,
        encounter_id INTEGER NOT NULL,
        transcript TEXT,
        audio_file_name TEXT,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (patient_id) REFERENCES patient(patient_id) ON DELETE CASCADE,
        FOREIGN KEY (healthcare_id) REFERENCES healthcare_professional(healthcare_id) ON DELETE CASCADE,
        FOREIGN KEY (encounter_id) REFERENCES encounter(encounter_id) ON DELETE CASCADE
    );

    CREATE TABLE IF NOT EXISTS clinical_summary (
        summary_id INTEGER PRIMARY KEY AUTOINCREMENT,
        note_id INTEGER NOT NULL,
        summary_text TEXT NOT NULL,
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        FOREIGN KEY (note_id) REFERENCES clinical_note(note_id) ON DELETE CASCADE
    );

    CREATE INDEX IF NOT EXISTS idx_encounter_patient_id ON encounter(patient_id);
    CREATE INDEX IF NOT EXISTS idx_encounter_healthcare_id ON encounter(healthcare_id);
    CREATE INDEX IF NOT EXISTS idx_clinical_note_patient_id ON clinical_note(patient_id);
    CREATE INDEX IF NOT EXISTS idx_clinical_note_healthcare_id ON clinical_note(healthcare_id);
    CREATE INDEX IF NOT EXISTS idx_clinical_note_encounter_id ON clinical_note(encounter_id);
    CREATE INDEX IF NOT EXISTS idx_clinical_summary_note_id ON clinical_summary(note_id);
    """
    conn.executescript(schema)
    conn.commit()


init_database()


# =========================
# DEMO SEED DATA
# =========================
def seed_demo_data() -> None:
    provider = conn.execute(
        "SELECT healthcare_id FROM healthcare_professional WHERE email = ?",
        ("richardson@example.com",),
    ).fetchone()

    if provider is None:
        conn.execute(
            """
            INSERT INTO healthcare_professional (name, specialization, role, email)
            VALUES (?, ?, ?, ?)
            """,
            ("Dr. Richardson", "Cardiology", "Clinical Research Lead", "richardson@example.com"),
        )
        conn.commit()

    patient = conn.execute(
        "SELECT patient_id FROM patient WHERE name = ?",
        ("John Carter",),
    ).fetchone()

    if patient is None:
        conn.execute(
            """
            INSERT INTO patient (name, dob, gender, contact_info)
            VALUES (?, ?, ?, ?)
            """,
            ("John Carter", "1990-05-14", "Male", "555-123-4567"),
        )
        conn.commit()

    existing_note = conn.execute("SELECT note_id FROM clinical_note LIMIT 1").fetchone()
    if existing_note is not None:
        return

    provider_id = conn.execute(
        "SELECT healthcare_id FROM healthcare_professional WHERE email = ?",
        ("richardson@example.com",),
    ).fetchone()["healthcare_id"]
    patient_id = conn.execute(
        "SELECT patient_id FROM patient WHERE name = ?",
        ("John Carter",),
    ).fetchone()["patient_id"]

    cur = conn.execute(
        """
        INSERT INTO encounter (patient_id, healthcare_id, encounter_date, reason)
        VALUES (?, ?, ?, ?)
        """,
        (patient_id, provider_id, "2025-04-23", "Routine cardiovascular stress test follow-up"),
    )
    encounter_id = cur.lastrowid

    cur = conn.execute(
        """
        INSERT INTO clinical_note (patient_id, healthcare_id, encounter_id, transcript, audio_file_name)
        VALUES (?, ?, ?, ?, ?)
        """,
        (
            patient_id,
            provider_id,
            encounter_id,
            "Patient discussed mild fatigue and follow-up after stress testing. No acute distress reported.",
            "session_20250423_patient1.wav",
        ),
    )
    note_id = cur.lastrowid

    conn.execute(
        """
        INSERT INTO clinical_summary (note_id, summary_text)
        VALUES (?, ?)
        """,
        (
            note_id,
            "Patient remains stable. Mild cardiovascular strain noted. Follow-up recommended.",
        ),
    )
    conn.commit()


seed_demo_data()


# =========================
# SESSION STATE
# =========================
if "page" not in st.session_state:
    st.session_state.page = "Documentation Lab"

if "selected_patient_id" not in st.session_state:
    first_patient = conn.execute(
        "SELECT patient_id FROM patient ORDER BY patient_id LIMIT 1"
    ).fetchone()
    st.session_state.selected_patient_id = first_patient["patient_id"] if first_patient else None

if "report_messages" not in st.session_state:
    st.session_state.report_messages = [
        {
            "role": "assistant",
            "content": (
                "Hello! I've analyzed your report. You can ask me things like "
                '"What does systolic pressure mean?" or '
                '"Should I be concerned about this summary?"'
            ),
        }
    ]


# =========================
# HELPERS
# =========================
def save_uploaded_file(uploaded_file) -> str:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    safe_name = f"{timestamp}_{uploaded_file.name}"
    file_path = os.path.join(UPLOAD_FOLDER, safe_name)
    with open(file_path, "wb") as f:
        f.write(uploaded_file.getbuffer())
    return safe_name


def get_or_create_provider() -> int:
    row = conn.execute(
        "SELECT healthcare_id FROM healthcare_professional WHERE email = ?",
        ("richardson@example.com",),
    ).fetchone()
    if row:
        return row["healthcare_id"]

    cur = conn.execute(
        """
        INSERT INTO healthcare_professional (name, specialization, role, email)
        VALUES (?, ?, ?, ?)
        """,
        ("Dr. Richardson", "Cardiology", "Clinical Research Lead", "richardson@example.com"),
    )
    conn.commit()
    return cur.lastrowid


def get_or_create_patient(patient_name: str) -> int:
    row = conn.execute(
        "SELECT patient_id FROM patient WHERE name = ?",
        (patient_name.strip(),),
    ).fetchone()
    if row:
        return row["patient_id"]

    cur = conn.execute(
        """
        INSERT INTO patient (name, dob, gender, contact_info)
        VALUES (?, ?, ?, ?)
        """,
        (patient_name.strip(), None, "Prefer not to say", None),
    )
    conn.commit()
    return cur.lastrowid


def save_clinical_record(patient_name: str, file_name: str, transcript: str, summary_text: str):
    patient_id = get_or_create_patient(patient_name)
    healthcare_id = get_or_create_provider()

    cur = conn.execute(
        """
        INSERT INTO encounter (patient_id, healthcare_id, encounter_date, reason)
        VALUES (?, ?, ?, ?)
        """,
        (
            patient_id,
            healthcare_id,
            datetime.now().strftime("%Y-%m-%d"),
            "Documentation lab upload",
        ),
    )
    encounter_id = cur.lastrowid

    cur = conn.execute(
        """
        INSERT INTO clinical_note (patient_id, healthcare_id, encounter_id, transcript, audio_file_name)
        VALUES (?, ?, ?, ?, ?)
        """,
        (patient_id, healthcare_id, encounter_id, transcript, file_name),
    )
    note_id = cur.lastrowid

    conn.execute(
        """
        INSERT INTO clinical_summary (note_id, summary_text)
        VALUES (?, ?)
        """,
        (note_id, summary_text),
    )
    conn.commit()
    return patient_id, encounter_id, note_id


def get_recent_sessions(limit: int = 6):
    return conn.execute(
        """
        SELECT
            cn.note_id,
            p.name AS patient_name,
            cn.audio_file_name,
            cn.created_at,
            cs.summary_text
        FROM clinical_note cn
        JOIN patient p ON p.patient_id = cn.patient_id
        LEFT JOIN clinical_summary cs ON cs.note_id = cn.note_id
        ORDER BY cn.note_id DESC
        LIMIT ?
        """,
        (limit,),
    ).fetchall()


def get_last_session():
    return conn.execute(
        """
        SELECT
            cn.note_id,
            p.patient_id,
            p.name AS patient_name,
            cn.audio_file_name,
            cn.created_at,
            cs.summary_text,
            cn.transcript
        FROM clinical_note cn
        JOIN patient p ON p.patient_id = cn.patient_id
        LEFT JOIN clinical_summary cs ON cs.note_id = cn.note_id
        ORDER BY cn.note_id DESC
        LIMIT 1
        """
    ).fetchone()


def get_all_patients():
    return conn.execute(
        "SELECT patient_id, name FROM patient ORDER BY name"
    ).fetchall()


def get_patient_report(patient_id: int):
    return conn.execute(
        """
        SELECT
            p.patient_id,
            p.name AS patient_name,
            p.dob,
            p.gender,
            p.contact_info,
            hp.name AS provider_name,
            hp.specialization,
            e.encounter_date,
            e.reason,
            cn.note_id,
            cn.audio_file_name,
            cn.transcript,
            cn.created_at AS note_created_at,
            cs.summary_text,
            cs.created_at AS summary_created_at
        FROM patient p
        LEFT JOIN encounter e ON e.patient_id = p.patient_id
        LEFT JOIN healthcare_professional hp ON hp.healthcare_id = e.healthcare_id
        LEFT JOIN clinical_note cn ON cn.encounter_id = e.encounter_id
        LEFT JOIN clinical_summary cs ON cs.note_id = cn.note_id
        WHERE p.patient_id = ?
        ORDER BY cn.note_id DESC
        LIMIT 1
        """,
        (patient_id,),
    ).fetchone()


def generate_demo_medical_notes(patient_name: str, file_name: str) -> tuple[str, str]:
    transcript = f"""
Patient Name: {patient_name}

Session Transcript:
Audio from session file \"{file_name}\" was reviewed.
Patient discussed current symptoms and follow-up concerns.
Provider reviewed recent condition updates.
No emergency findings were noted during this recorded session.
""".strip()

    summary = f"""
Patient presents as stable overall. The uploaded session for {patient_name} was reviewed.
Symptoms and follow-up concerns were discussed, and no emergency findings were noted.
Recommend clinician review and standard follow-up as needed.
""".strip()

    return transcript, summary


def generate_demo_report_response(prompt: str, report_row) -> str:
    prompt_lower = prompt.lower()
    summary_text = report_row["summary_text"] if report_row and report_row["summary_text"] else "the current report"

    if "summary" in prompt_lower:
        return f"The summary says: {summary_text}"
    if "patient" in prompt_lower and report_row:
        return f"This report is for {report_row['patient_name']}."
    if "date" in prompt_lower and report_row and report_row["encounter_date"]:
        return f"The most recent encounter on this report is dated {report_row['encounter_date']}."
    if "audio" in prompt_lower and report_row and report_row["audio_file_name"]:
        return f"The note is linked to the audio file {report_row['audio_file_name']}."
    if "transcript" in prompt_lower and report_row and report_row["transcript"]:
        return f"The transcript notes: {report_row['transcript']}"
    return (
        "This is a demo response based on the selected patient report. Later, you can connect "
        "this to a real LLM that answers directly from the stored summary and transcript."
    )


# =========================
# CUSTOM CSS
# =========================
st.markdown(
    """
<style>
    .stApp { background-color: #f4f6fb; }
    section[data-testid="stSidebar"] { background-color: #ffffff; border-right: 1px solid #e5e7eb; }
    .profile-wrap { text-align: left; padding-top: 8px; padding-bottom: 16px; }
    .profile-img { width: 70px; height: 70px; border-radius: 50%; margin-bottom: 10px; }
    .profile-name { font-size: 1.35rem; font-weight: 700; color: #114b9a; margin-bottom: 0.15rem; }
    .profile-role { color: #4b5563; font-size: 0.98rem; margin-bottom: 0.2rem; }
    .profile-id { color: #94a3b8; font-size: 0.95rem; }
    .main-title { font-size: 2.1rem; font-weight: 700; color: #114b9a; margin-bottom: 0.25rem; }
    .sub-text { color: #4b5563; font-size: 1rem; margin-bottom: 1.4rem; }
    .upload-card { background: #f7fafc; border: 2px dashed #5aa8a0; border-radius: 16px; padding: 28px; min-height: 290px; }
    .side-card { background: white; border-radius: 16px; padding: 18px; box-shadow: 0 2px 12px rgba(0,0,0,0.05); margin-bottom: 18px; }
    .session-card { background: white; border-radius: 14px; padding: 14px; margin-bottom: 12px; box-shadow: 0 2px 10px rgba(0,0,0,0.04); }
    .badge-ready { display: inline-block; background: #dff5ea; color: #157347; border-radius: 999px; padding: 3px 10px; font-size: 0.8rem; font-weight: 600; }
    .small-muted { color: #6b7280; font-size: 0.92rem; }
    .report-meta { color: #6b7280; font-size: 0.95rem; margin-bottom: 1rem; }
    .report-card { background: white; border-radius: 18px; padding: 26px 28px; box-shadow: 0 4px 18px rgba(0,0,0,0.05); margin-bottom: 18px; }
    .report-card h3 { color: #0f172a; margin-top: 0; margin-bottom: 0.85rem; font-size: 1.15rem; }
    .report-divider { border-top: 1px solid #eef2f7; margin: 0.75rem 0 1rem 0; }
    .foot-note { text-align: center; color: #94a3b8; font-size: 0.8rem; margin-top: 8px; }
    .chat-section-title { font-size: 1.15rem; font-weight: 700; color: #0f172a; margin-bottom: 0.85rem; }
</style>
""",
    unsafe_allow_html=True,
)


# =========================
# SIDEBAR
# =========================
with st.sidebar:
    st.markdown(
        """
    <div class="profile-wrap">
        <img class="profile-img" src="https://cdn-icons-png.flaticon.com/512/3135/3135715.png">
        <div class="profile-name">Dr. Richardson</div>
        <div class="profile-role">Clinical Research Lead</div>
        <div class="profile-id">Hospital ID: 8842</div>
    </div>
    """,
        unsafe_allow_html=True,
    )

    patient_options = get_all_patients()
    if patient_options:
        patient_name_map = {row["name"]: row["patient_id"] for row in patient_options}
        selected_name = st.selectbox(
            "Current Patient",
            options=list(patient_name_map.keys()),
            index=max(0, list(patient_name_map.values()).index(st.session_state.selected_patient_id))
            if st.session_state.selected_patient_id in patient_name_map.values()
            else 0,
        )
        st.session_state.selected_patient_id = patient_name_map[selected_name]

    page = st.radio(
        "Navigation",
        ["Patient Records", "Documentation Lab", "Patient Medical Report", "Archives", "System Logs"],
        index=["Patient Records", "Documentation Lab", "Patient Medical Report", "Archives", "System Logs"].index(
            st.session_state.page
        ),
    )
    st.session_state.page = page


# =========================
# PAGE: PATIENT RECORDS
# =========================
if st.session_state.page == "Patient Records":
    st.markdown('<div class="main-title">Patient Records</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="sub-text">View patient history, summaries, diagnoses, and visit information.</div>',
        unsafe_allow_html=True,
    )

    patient_row = get_patient_report(st.session_state.selected_patient_id)
    if not patient_row:
        st.info("No patient record found.")
    else:
        st.markdown('<div class="side-card">', unsafe_allow_html=True)
        st.write(f"**Patient Name:** {patient_row['patient_name']}")
        st.write(f"**DOB:** {patient_row['dob'] or 'Not set'}")
        st.write(f"**Gender:** {patient_row['gender'] or 'Not set'}")
        st.write(f"**Contact Info:** {patient_row['contact_info'] or 'Not set'}")
        st.write(f"**Last Encounter Date:** {patient_row['encounter_date'] or 'No encounter yet'}")
        st.write(f"**Reason:** {patient_row['reason'] or 'Not set'}")
        st.markdown('</div>', unsafe_allow_html=True)


# =========================
# PAGE: DOCUMENTATION LAB
# =========================
elif st.session_state.page == "Documentation Lab":
    st.markdown('<div class="main-title">Clinical Research Lab</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="sub-text">Upload patient audio files to generate AI-powered summaries and clinical notes.</div>',
        unsafe_allow_html=True,
    )

    left_col, right_col = st.columns([2.3, 1])

    with left_col:
        st.markdown('<div class="upload-card">', unsafe_allow_html=True)
        st.subheader("Upload Patient Audio")
        patient_name = st.text_input("Patient Name")
        uploaded_audio = st.file_uploader(
            "Drag and drop files or click to browse local storage",
            type=["mp3", "wav", "m4a", "aac"],
        )
        st.markdown(
            '<div class="small-muted">Supported file types: MP3, WAV, M4A, AAC</div>',
            unsafe_allow_html=True,
        )
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("<div style='height:14px'></div>", unsafe_allow_html=True)
        button_col1, button_col2 = st.columns(2)

        with button_col1:
            generate_notes_clicked = st.button("Generate Medical Notes", use_container_width=True)
        with button_col2:
            review_last_clicked = st.button("Review Last Session", use_container_width=True)

        if generate_notes_clicked:
            if not patient_name.strip():
                st.error("Please enter the patient name.")
            elif uploaded_audio is None:
                st.error("Please upload an audio file first.")
            else:
                saved_file_name = save_uploaded_file(uploaded_audio)
                transcript, summary = generate_demo_medical_notes(patient_name, saved_file_name)
                patient_id, _, _ = save_clinical_record(patient_name, saved_file_name, transcript, summary)
                st.session_state.selected_patient_id = patient_id
                st.success("Audio uploaded and medical notes generated and saved to the database.")
                st.text_area("Generated Clinical Summary", summary, height=220)
                st.text_area("Stored Transcript", transcript, height=220)

        if review_last_clicked:
            last_session = get_last_session()
            if last_session:
                st.markdown("### Last Session Review")
                st.write(f"**Patient:** {last_session['patient_name']}")
                st.write(f"**Audio File:** {last_session['audio_file_name']}")
                st.write(f"**Created At:** {last_session['created_at']}")
                st.text_area("Clinical Summary", last_session['summary_text'] or "", height=180)
                st.text_area("Transcript", last_session['transcript'] or "", height=180)
            else:
                st.warning("No previous sessions found.")

    with right_col:
        st.markdown('<div class="side-card">', unsafe_allow_html=True)
        st.subheader("Recent Sessions")
        recent_sessions = get_recent_sessions(limit=6)
        if recent_sessions:
            for session in recent_sessions:
                st.markdown(
                    f"""
                    <div class="session-card">
                        <div style="font-weight:700; color:#0f172a;">{session['patient_name']}</div>
                        <div style="color:#64748b; font-size:0.9rem; margin:4px 0 8px 0;">{session['created_at']}</div>
                        <div style="font-size:0.95rem; margin-bottom:8px;">{session['audio_file_name'] or 'No audio file'}</div>
                        <span class="badge-ready">Ready</span>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
        else:
            st.write("No recent sessions yet.")
        st.markdown('</div>', unsafe_allow_html=True)

        st.markdown('<div class="side-card" style="background:#0f4c97; color:white;">', unsafe_allow_html=True)
        st.markdown("### AI Insights Tool")
        st.write("This tool stores summaries and transcripts in the normalized SQLite database.")
        st.button("Learn More", key="learn_more_btn")
        st.markdown("</div>", unsafe_allow_html=True)


# =========================
# PAGE: PATIENT MEDICAL REPORT
# =========================
elif st.session_state.page == "Patient Medical Report":
    patient_row = get_patient_report(st.session_state.selected_patient_id)

    if not patient_row:
        st.info("No report found for the selected patient.")
    else:
        st.markdown(
            f'<div class="report-meta">Patient: {patient_row["patient_name"]} • Encounter: {patient_row["encounter_date"] or "Not set"} • Note ID: #{patient_row["note_id"] or "N/A"}</div>',
            unsafe_allow_html=True,
        )

        st.markdown(
            f"""
            <div class="report-card">
                <h3>Clinical Report</h3>
                <div class="report-divider"></div>
                <div style="color:#334155; font-size:1.02rem; line-height:1.6;">
                    {patient_row['summary_text'] or 'No summary available yet.'}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        st.markdown(
            f"""
            <div class="report-card">
                <h3>Explanation of Report</h3>
                <div class="report-divider"></div>
                <div style="color:#334155; font-size:1rem; line-height:1.6;">
                    Provider: {patient_row['provider_name'] or 'Not set'}<br>
                    Specialization: {patient_row['specialization'] or 'Not set'}<br><br>
                    Encounter reason: {patient_row['reason'] or 'Not set'}<br><br>
                    Transcript preview: {patient_row['transcript'] or 'No transcript available.'}
                </div>
            </div>
            """,
            unsafe_allow_html=True,
        )

        for message in st.session_state.report_messages:
            with st.chat_message(message["role"]):
                st.markdown(message["content"])

        if prompt := st.chat_input("Ask a question about the report..."):
            st.session_state.report_messages.append({"role": "user", "content": prompt})
            response = generate_demo_report_response(prompt, patient_row)
            st.session_state.report_messages.append({"role": "assistant", "content": response})
            st.rerun()

        st.markdown(
            '<div class="foot-note">AI results should be verified by your healthcare provider.</div>',
            unsafe_allow_html=True,
        )


# =========================
# PAGE: ARCHIVES
# =========================
elif st.session_state.page == "Archives":
    st.markdown('<div class="main-title">Archives</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="sub-text">Review previously uploaded sessions and older documentation.</div>',
        unsafe_allow_html=True,
    )

    sessions = get_recent_sessions(limit=20)
    if sessions:
        for session in sessions:
            with st.expander(f"{session['patient_name']} - {session['created_at']}"):
                st.write(f"**Audio File:** {session['audio_file_name'] or 'None'}")
                st.text_area(
                    "Stored Summary",
                    session['summary_text'] or "No saved summary",
                    height=200,
                    key=f"archive_{session['note_id']}",
                )
    else:
        st.info("No archived sessions yet.")


# =========================
# PAGE: SYSTEM LOGS
# =========================
elif st.session_state.page == "System Logs":
    st.markdown('<div class="main-title">System Logs</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="sub-text">View recent platform activity and processing events.</div>',
        unsafe_allow_html=True,
    )

    sessions = get_recent_sessions(limit=10)
    if sessions:
        for session in sessions:
            st.markdown(
                f"""
                <div class="side-card">
                    <b>Clinical Note Saved</b><br>
                    Patient: {session['patient_name']}<br>
                    Audio File: {session['audio_file_name'] or 'None'}<br>
                    Time: {session['created_at']}
                </div>
                """,
                unsafe_allow_html=True,
            )
    else:
        st.info("No logs available yet.")
