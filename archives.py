import streamlit as st

from app_data import get_recent_sessions


def render() -> None:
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
                    session["summary_text"] or "No saved summary",
                    height=200,
                    key=f"archive_{session['note_id']}",
                )
    else:
        st.info("No archived sessions yet.")
