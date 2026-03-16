# main.py
from voice import listen
from brain import speak, ask_ai
from commands import run
from wake_word import detect_wake_word

speak("Jarvis online")

while True:
    # Wait for wake word
    if detect_wake_word():
        speak("Yes?")
        command = listen()
        if command:
            run(command, speak, ask_ai)