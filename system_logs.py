import streamlit as st

from app_data import get_recent_sessions


def render() -> None:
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
