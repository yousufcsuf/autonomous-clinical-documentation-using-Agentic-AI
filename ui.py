import streamlit as st

REPORT_WELCOME_MESSAGE = {
    "role": "assistant",
    "content": (
        "Hello. I can answer questions based on the selected patient report, "
        "including the summary and clinical meeting notes."
    ),
}


def reset_report_chat() -> None:
    st.session_state.report_messages = [REPORT_WELCOME_MESSAGE.copy()]


def init_session_state(conn) -> None:
    if "page" not in st.session_state:
        st.session_state.page = "Documentation Lab"

    if "selected_patient_id" not in st.session_state:
        first_patient = conn.execute(
            "SELECT patient_id FROM patient ORDER BY patient_id LIMIT 1"
        ).fetchone()
        st.session_state.selected_patient_id = first_patient["patient_id"] if first_patient else None

    if "report_messages" not in st.session_state:
        reset_report_chat()

    if "pending_clinical_review" not in st.session_state:
        st.session_state.pending_clinical_review = None

    if "pending_review_counter" not in st.session_state:
        st.session_state.pending_review_counter = 0


def inject_css() -> None:
    st.markdown(
        """
<style>
    .stApp { background-color: #f4f6fb; }
    section[data-testid="stSidebar"] {
        background-color: #ffffff;
        border-right: 1px solid #e5e7eb;
    }
    .profile-wrap { text-align: left; padding-top: 8px; padding-bottom: 16px; }
    .profile-img { width: 70px; height: 70px; border-radius: 50%; margin-bottom: 10px; }
    .profile-name { font-size: 1.35rem; font-weight: 700; color: #114b9a; margin-bottom: 0.15rem; }
    .profile-role { color: #4b5563; font-size: 0.98rem; margin-bottom: 0.2rem; }
    .profile-id { color: #94a3b8; font-size: 0.95rem; }
    .main-title { font-size: 2.1rem; font-weight: 700; color: #114b9a; margin-bottom: 0.25rem; }
    .sub-text { color: #4b5563; font-size: 1rem; margin-bottom: 1.4rem; }
    .upload-card {
        background: #f7fafc;
        border: 2px dashed #5aa8a0;
        border-radius: 16px;
        padding: 28px;
        min-height: 290px;
    }
    .side-card {
        background: white;
        border-radius: 16px;
        padding: 18px;
        box-shadow: 0 2px 12px rgba(0,0,0,0.05);
        margin-bottom: 18px;
    }
    .session-card {
        background: white;
        border-radius: 14px;
        padding: 14px;
        margin-bottom: 12px;
        box-shadow: 0 2px 10px rgba(0,0,0,0.04);
    }
    .badge-ready {
        display: inline-block;
        background: #dff5ea;
        color: #157347;
        border-radius: 999px;
        padding: 3px 10px;
        font-size: 0.8rem;
        font-weight: 600;
    }
    .small-muted { color: #6b7280; font-size: 0.92rem; }
    .report-meta { color: #6b7280; font-size: 0.95rem; margin-bottom: 1rem; }
    .report-card {
        background: white;
        border-radius: 18px;
        padding: 26px 28px;
        box-shadow: 0 4px 18px rgba(0,0,0,0.05);
        margin-bottom: 18px;
    }
    .report-card h3 { color: #0f172a; margin-top: 0; margin-bottom: 0.85rem; font-size: 1.15rem; }
    .report-divider { border-top: 1px solid #eef2f7; margin: 0.75rem 0 1rem 0; }
    .foot-note { text-align: center; color: #94a3b8; font-size: 0.8rem; margin-top: 8px; }
</style>
""",
        unsafe_allow_html=True,
    )
