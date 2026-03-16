# wake_word.py
import speech_recognition as sr

def detect_wake_word():
    r = sr.Recognizer()
    with sr.Microphone() as source:
        print("Waiting for wake word...")
        r.adjust_for_ambient_noise(source)
        audio = r.listen(source)

    try:
        command = r.recognize_google(audio)
        if "jarvis" in command.lower():
            return True
    except:
        pass
    return False