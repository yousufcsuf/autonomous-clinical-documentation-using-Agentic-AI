#  Autonomous Clinical Documentation System

<div align="center">

### AI-Powered Clinical Documentation Assistant

*An intelligent healthcare documentation platform built with Streamlit, Whisper, LangChain, Gemini AI, and SQLite.*





</div>





#  Installation Guide

## 1️ Clone the Repository

```bash
git clone https://github.com/yousufcsuf/autonomous-clinical-documentation-using-Agentic-AI.git
cd Autonomous_Clinical_Documentation
```

---

## 2️ Create a Virtual Environment

### Windows

```bash
python -m venv myenv
myenv\Scripts\activate
```

## 3️ Install Dependencies

```bash
pip install -r requirements.txt
```

---

## API KEY

You can get your Gemini API key from:

[https://makersuite.google.com/app/apikey](https://makersuite.google.com/app/apikey)

Paste the API Key on the left side bar Gemini API Key

---

#  How to Run the Application

## Start the Streamlit App

```bash
streamlit run frontend.py
```

---

#  Access the Application

After launching, open your browser:

```text
http://localhost:8501
```

---

#  Application Workflow

## Step 1 # Upload Audio

* Upload a doctor-patient conversation
* Supported formats: MP3/WAV

## Step 2 # AI Transcription

* Whisper converts speech into text
* Transcript stored in the database

## Step 3 # Clinical Documentation

* AI generates structured clinical notes
* SOAP-style formatting supported

## Step 4 # Summarization & QA

* Generate patient summaries
* Ask clinical questions about reports

## Step 5 # Persistent Storage

* Clinical notes saved into SQLite database
* Patient encounter history maintained

---

#  Example Features

##  AI SOAP Note Generation

```text
S - Subjective
Patient reports mild fatigue and chest discomfort.

O - Objective
Vitals stable. No acute distress observed.

A - Assessment
Possible cardiovascular strain.

P - Plan
Recommend follow-up stress testing.
```

---

#  Database Schema

Core entities:

* Healthcare Professionals
* Patients
* Clinical Notes
* Clinical Summaries

The database is automatically initialized during application startup.

---

#  Demo Audio Included

The project includes:

```bash
doctor_patient.mp3
```

You can use it to test the transcription and documentation pipeline.

---















<div align="center">


</div>
