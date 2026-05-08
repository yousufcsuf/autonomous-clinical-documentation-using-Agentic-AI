from gtts import gTTS

text = """Doctor: Hi, thanks for coming in today...
Patient: Okay… is everything alright?
Doctor: I’m concerned about your current weight...
"""

tts = gTTS(text)
tts.save("doctor_patient.mp3")