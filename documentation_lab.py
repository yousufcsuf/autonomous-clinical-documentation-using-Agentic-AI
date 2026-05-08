import os

import librosa
import streamlit as st
import torch
import whisper
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import PromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI


# ==========================================
# 1. MODEL LOADING
# ==========================================
@st.cache_resource(show_spinner=False)
def load_whisper_model():
    """Load Whisper once so Streamlit does not reload it on every button click."""
    device = "cuda" if torch.cuda.is_available() else "cpu"
    return whisper.load_model("base", device=device)


# ==========================================
# 2. AUDIO TRANSCRIPTION
# ==========================================
def transcribe_audio_file(audio_path: str) -> str:
    """Convert an uploaded audio file into transcript text."""
    if not os.path.exists(audio_path):
        raise FileNotFoundError(f"Audio file was not found: {audio_path}")

    stt_model = load_whisper_model()

    # librosa loads MP3/WAV/M4A/AAC into a format Whisper can process.
    audio_data, _ = librosa.load(audio_path, sr=16000)
    result = stt_model.transcribe(audio_data, fp16=False)

    transcript = result.get("text", "").strip()
    if not transcript:
        raise ValueError("Whisper did not detect any speech in the uploaded audio file.")

    return transcript


# ==========================================
# 3. PROMPT TEMPLATES
# ==========================================
notes_template = """
You are a clinical documentation assistant used for medical note structuring.
Your task is to convert a medical transcript into clinical meeting notes using SOAP format.

IMPORTANT RULES:
- Use ONLY information explicitly stated in the transcript.
- Do NOT infer diagnosis, conditions, medications, procedures, or missing symptoms.
- If information is not present, write "Not mentioned".
- Keep the notes clear, professional, and useful for clinician review.

SOAP FORMAT:
S (Subjective): Symptoms, complaints, patient concerns, and patient-reported history.
O (Objective): Observable or measurable information stated in the transcript.
A (Assessment): Cautious interpretation based only on stated information. Do not diagnose unless stated.
P (Plan): Actions, next steps, follow-up instructions, or referrals stated in the transcript.

Transcript:
{context}

Return clean clinical meeting notes in structured SOAP format.
"""


report_template = """
You are a senior clinical assistant. Create a structured clinical report using the transcript and the clinical meeting notes.

Use this structure:
1. Patient Summary
2. Clinical Findings
3. Diagnosis Impression
4. Recommendations
5. Follow-up Plan

Rules:
- Use ONLY provided information from the transcript and clinical meeting notes.
- Do NOT invent medical facts.
- Do NOT add diagnosis, treatment, medication, urgency, or risk level unless clearly stated.
- If information is missing, write "Not mentioned in transcript".

Transcript:
{context}

Clinical Meeting Notes:
{notes}

Generate the clinical report:
"""


# ==========================================
# 4. GENERATION FUNCTION USED BY STREAMLIT
# ==========================================
def generate_notes_and_summary(audio_path: str, google_api_key: str) -> tuple[str, str]:
    """
    Pipeline:
    audio file -> Whisper transcript -> notes_template -> clinical meeting notes
    -> report_template -> generated clinical summary/report.

    Returns:
        clinical_notes, clinical_summary
    """
    if not google_api_key or not google_api_key.strip():
        raise ValueError("Gemini API key is required.")

    os.environ["GOOGLE_API_KEY"] = google_api_key.strip()

    transcript = transcribe_audio_file(audio_path)

    llm = ChatGoogleGenerativeAI(
        model="gemini-2.5-flash",
        temperature=0.3,
    )

    notes_prompt = PromptTemplate.from_template(notes_template)
    notes_chain = notes_prompt | llm | StrOutputParser()
    clinical_notes = notes_chain.invoke({"context": transcript})

    report_prompt = PromptTemplate.from_template(report_template)
    report_chain = report_prompt | llm | StrOutputParser()
    clinical_summary = report_chain.invoke({
        "context": transcript,
        "notes": clinical_notes,
    })

    return clinical_notes, clinical_summary


# ==========================================
# 5. STREAMLIT PAGE RENDERER
# ==========================================
def render(google_api_key: str) -> None:
    import os
    import streamlit as st

    from app_data import (
        UPLOAD_FOLDER,
        get_last_session,
        get_recent_sessions,
        save_clinical_record,
        save_uploaded_file,
    )

    st.markdown('<div class="main-title">Clinical Research Lab</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="sub-text">Upload patient audio files to generate summaries and clinical notes.</div>',
        unsafe_allow_html=True,
    )

    left_col, right_col = st.columns([2.3, 1])

    with left_col:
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
            elif not google_api_key.strip():
                st.error("Please enter your Gemini API key in the sidebar first.")
            else:
                saved_file_name = save_uploaded_file(uploaded_audio)
                audio_path = os.path.join(UPLOAD_FOLDER, saved_file_name)

                try:
                    with st.spinner("Transcribing audio and generating clinical notes for review..."):
                        clinical_notes, clinical_summary = generate_notes_and_summary(
                            audio_path=audio_path,
                            google_api_key=google_api_key.strip(),
                        )

                    st.session_state.pending_review_counter += 1
                    st.session_state.pending_clinical_review = {
                        "patient_name": patient_name.strip(),
                        "saved_file_name": saved_file_name,
                        "audio_path": audio_path,
                        "summary": clinical_summary,
                        "notes": clinical_notes,
                        "review_id": st.session_state.pending_review_counter,
                    }

                    st.info("Draft notes and summary generated. Review them below before saving to the database.")
                    st.rerun()
                except Exception as e:
                    st.error(f"Could not process the audio file: {e}")

        pending_review = st.session_state.pending_clinical_review

        if pending_review:
            st.markdown("### Doctor Review Required")
            st.write(f"**Patient:** {pending_review['patient_name']}")
            st.write(f"**Audio File:** {pending_review['saved_file_name']}")

            review_id = pending_review.get("review_id", 0)
            summary_key = f"pending_summary_edit_{review_id}"
            notes_key = f"pending_notes_edit_{review_id}"

            edited_summary = st.text_area(
                "Generated Clinical Summary - Pending Approval",
                value=pending_review.get("summary", ""),
                key=summary_key,
                height=260,
            )

            edited_notes = st.text_area(
                "Clinical Meeting Notes - Pending Approval",
                value=pending_review.get("notes", ""),
                key=notes_key,
                height=260,
            )

            approve_col, deny_col = st.columns(2)

            with approve_col:
                approve_clicked = st.button(
                    "Approve and Save to Database",
                    type="primary",
                    use_container_width=True,
                )

            with deny_col:
                deny_clicked = st.button("Deny and Regenerate", use_container_width=True)

            if approve_clicked:
                patient_id, _, _ = save_clinical_record(
                    pending_review["patient_name"],
                    pending_review["saved_file_name"],
                    st.session_state.get(notes_key, edited_notes),
                    st.session_state.get(summary_key, edited_summary),
                )

                st.session_state.selected_patient_id = patient_id
                st.session_state.pending_clinical_review = None
                st.success("Doctor approved. Clinical notes and summary saved to the database.")
                st.rerun()

            if deny_clicked:
                audio_path = pending_review.get("audio_path")

                if not audio_path or not os.path.exists(audio_path):
                    st.error("The uploaded audio file could not be found. Please upload the audio again.")
                elif not google_api_key.strip():
                    st.error("Please enter your Gemini API key in the sidebar first.")
                else:
                    try:
                        with st.spinner("Regenerating clinical notes and summary from the same audio file..."):
                            regenerated_notes, regenerated_summary = generate_notes_and_summary(
                                audio_path=audio_path,
                                google_api_key=google_api_key.strip(),
                            )

                        st.session_state.pending_review_counter += 1
                        st.session_state.pending_clinical_review = {
                            "patient_name": pending_review["patient_name"],
                            "saved_file_name": pending_review["saved_file_name"],
                            "audio_path": audio_path,
                            "summary": regenerated_summary,
                            "notes": regenerated_notes,
                            "review_id": st.session_state.pending_review_counter,
                        }

                        st.info("New draft generated. Review the regenerated notes and summary below.")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Could not regenerate the notes and summary: {e}")

        if review_last_clicked:
            last_session = get_last_session()

            if last_session:
                st.markdown("### Last Session Review")
                st.write(f"**Patient:** {last_session['patient_name']}")
                st.write(f"**Audio File:** {last_session['audio_file_name']}")
                st.write(f"**Created At:** {last_session['created_at']}")

                st.text_area("Clinical Summary", last_session["summary_text"] or "", height=180)
                st.text_area("Clinical Meeting Notes", last_session["transcript"] or "", height=180)
            else:
                st.warning("No previous sessions found.")

    with right_col:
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
        st.markdown("### AI Insights Tool")
        st.write("This tool stores summaries and transcripts in the SQLite database.")
        st.markdown("</div>", unsafe_allow_html=True)
