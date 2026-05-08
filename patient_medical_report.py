import streamlit as st

from app_data import get_patient_report
from smartqaSystems import generate_report_rag_response


def render(google_api_key: str) -> None:
    patient_row = get_patient_report(st.session_state.selected_patient_id)

    if not patient_row:
        st.info("No report found for the selected patient.")
        return

    st.markdown(
        f"""
        <div class="report-meta">
            Patient: {patient_row["patient_name"]}
            • Encounter: {patient_row["encounter_date"] or "Not set"}
            • Note ID: #{patient_row["note_id"] or "N/A"}
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        f"""
        <div class="report-card">
            <h3>Clinical Report Summary</h3>
            <div class="report-divider"></div>
            <div style="color:#334155; font-size:1.02rem; line-height:1.6;">
                {patient_row['summary_text'] or 'No summary available yet.'}
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("### Ask Questions About This Report")

    for message in st.session_state.report_messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    if prompt := st.chat_input("Ask a question about the report..."):
        st.session_state.report_messages.append({"role": "user", "content": prompt})

        with st.spinner("Searching report and generating answer..."):
            response = generate_report_rag_response(
                user_question=prompt,
                report_row=patient_row,
                google_api_key=google_api_key,
            )

        st.session_state.report_messages.append({"role": "assistant", "content": response})
        st.rerun()

    st.markdown(
        '<div class="foot-note">AI results should be verified by a healthcare provider.</div>',
        unsafe_allow_html=True,
    )
