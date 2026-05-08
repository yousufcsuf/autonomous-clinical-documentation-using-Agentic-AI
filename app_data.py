import os
import sqlite3
from datetime import datetime

DB_PATH = "healthcare_app.db"
UPLOAD_FOLDER = "uploaded_audio"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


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
        (note_id, "Patient remains stable. Mild cardiovascular strain noted. Follow-up recommended."),
    )
    conn.commit()


def initialize_app_data() -> None:
    init_database()
    seed_demo_data()


def get_patient_by_id(p_id):
    if not p_id:
        return None
    return conn.execute("SELECT * FROM patient WHERE patient_id = ?", (p_id,)).fetchone()


def get_all_patients():
    return conn.execute("SELECT patient_id, name FROM patient ORDER BY name").fetchall()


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
        (patient_id, healthcare_id, datetime.now().strftime("%Y-%m-%d"), "Documentation lab upload"),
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
