# brain.py
from huggingface_hub import InferenceClient
import pyttsx3

# Initialize voice engine
engine = pyttsx3.init()

# Initialize HuggingFace Inference API
client = InferenceClient(token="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")  # replace with your token

# Jarvis speaks
def speak(text):
    print("Jarvis:", text)
    engine.say(text)
    engine.runAndWait()

# Ask AI
def ask_ai(question):
    response = client.text_generation(
        model="gpt2",  # lightweight, cloud-based
        inputs=question,
        parameters={"max_new_tokens": 150}
    )
    return response[0]["generated_text"]