import streamlit as st

import archives
import documentation_lab
import patient_medical_report
import patient_records
import system_logs
from app_data import conn, get_all_patients, initialize_app_data
from ui import init_session_state, inject_css, reset_report_chat


st.set_page_config(
    page_title="Clinical Research Lab",
    page_icon="🩺",
    layout="wide",
)

initialize_app_data()
init_session_state(conn)
inject_css()


with st.sidebar:
    st.markdown(
        """
    <div class="profile-wrap">
        <img class="profile-img" src="https://cdn-icons-png.flaticon.com/512/3135/3135715.png">
        <div class="profile-name">Yousuf Abdullah</div>
        <div class="profile-role">Clinical Research Lead</div>
        <div class="profile-id">Hospital ID: 8842</div>
    </div>
    """,
        unsafe_allow_html=True,
    )

    google_api_key = st.text_input(
        "Gemini API Key",
        type="password",
        help="Used for audio summary generation and report chat.",
    )

    patient_options = get_all_patients()

    if patient_options:
        patient_name_map = {row["name"]: row["patient_id"] for row in patient_options}
        patient_names = list(patient_name_map.keys())
        patient_ids = list(patient_name_map.values())

        if st.session_state.selected_patient_id in patient_ids:
            selected_index = patient_ids.index(st.session_state.selected_patient_id)
        else:
            selected_index = 0

        selected_name = st.selectbox(
            "Current Patient",
            options=patient_names,
            index=selected_index,
        )

        new_patient_id = patient_name_map[selected_name]

        if new_patient_id != st.session_state.selected_patient_id:
            st.session_state.selected_patient_id = new_patient_id
            reset_report_chat()
            st.rerun()

        st.session_state.selected_patient_id = new_patient_id
    else:
        st.info("No patients yet. Add one from Patient Records.")

    page_options = [
        "Patient Records",
        "Documentation Lab",
        "Patient Medical Report",
        "Archives",
        "System Logs",
    ]

    page = st.radio(
        "Navigation",
        page_options,
        index=page_options.index(st.session_state.page),
    )

    if page != st.session_state.page:
        reset_report_chat()

    st.session_state.page = page


if st.session_state.page == "Patient Records":
    patient_records.render()
elif st.session_state.page == "Documentation Lab":
    documentation_lab.render(google_api_key)
elif st.session_state.page == "Patient Medical Report":
    patient_medical_report.render(google_api_key)
elif st.session_state.page == "Archives":
    archives.render()
elif st.session_state.page == "System Logs":
    system_logs.render()
