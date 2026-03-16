# commands.py
import webbrowser

memory = {}  # simple memory system

def run(command, speak, ask_ai):
    global memory

    # Simple commands
    if "hello" in command:
        speak("Hello! How can I help you today?")

    elif "open youtube" in command:
        speak("Opening YouTube")
        webbrowser.open("https://youtube.com")

    elif "remember my name" in command:
        name = command.split("remember my name")[-1].strip()
        memory["name"] = name
        speak(f"Okay, I will remember that your name is {name}")

    elif "what is my name" in command:
        if "name" in memory:
            speak(f"Your name is {memory['name']}")
        else:
            speak("I don't know your name yet.")

    # Fallback to AI
    else:
        answer = ask_ai(command)
        speak(answer)