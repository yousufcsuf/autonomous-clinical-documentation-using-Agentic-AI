import sqlite3

DB_NAME = "healthcare_app.db"

SCHEMA = """
PRAGMA foreign_keys = ON;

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

CREATE INDEX IF NOT EXISTS idx_encounter_patient_id
ON encounter(patient_id);

CREATE INDEX IF NOT EXISTS idx_encounter_healthcare_id
ON encounter(healthcare_id);

CREATE INDEX IF NOT EXISTS idx_clinical_note_patient_id
ON clinical_note(patient_id);

CREATE INDEX IF NOT EXISTS idx_clinical_note_healthcare_id
ON clinical_note(healthcare_id);

CREATE INDEX IF NOT EXISTS idx_clinical_note_encounter_id
ON clinical_note(encounter_id);

CREATE INDEX IF NOT EXISTS idx_clinical_summary_note_id
ON clinical_summary(note_id);
"""

def create_database() -> None:
    conn = sqlite3.connect(DB_NAME)
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.executescript(SCHEMA)
        conn.commit()
        print(f"Database '{DB_NAME}' created successfully.")
    finally:
        conn.close()

if __name__ == "__main__":
    create_database()