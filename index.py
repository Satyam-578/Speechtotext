import os
import time
import speech_recognition as sr
import subprocess
from openai import OpenAI

# --- OpenAI client using environment variable ---
api_key = os.getenv("OPENAI_API_KEY")
if not api_key:
    print("? ERROR: OPENAI_API_KEY not set in environment.")
    exit(1)

client = OpenAI(api_key=api_key)

# --- Speech recognition setup ---
recognizer = sr.Recognizer()

# Use USB mic index 1
mic_index = 1
try:
    mic = sr.Microphone(device_index=mic_index)
except OSError as e:
    print(f"? Could not access microphone at index {mic_index}:", e)
    exit(1)

# --- Text-to-Speech function ---
def speak(text):
    if not text.strip():
        return
    print("?? Speaking:", text)
    try:
        tmp_file = "/tmp/out.wav"
        subprocess.run(['pico2wave', f'-w={tmp_file}', text], check=True)
        subprocess.run(['aplay', tmp_file], check=True)
        os.remove(tmp_file)
    except Exception as e:
        print("? TTS error:", e)

# --- Chatbot response function ---
def chatbot_response(user_input):
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "You are a helpful Raspberry Pi voice assistant."},
                {"role": "user", "content": user_input}
            ]
        )
        reply = response.choices[0].message.content
        return reply
    except Exception as e:
        return f"Error: {e}"

# --- Introduction ---
intro_text = "Hello! I am your Raspberry Pi voice assistant. You can now give me commands."
print("?? Bot:", intro_text)
speak(intro_text)

# --- Main loop ---
print("?? Listening for your commands... Press Ctrl+C to stop.")
while True:
    try:
        with mic as source:
            print("?? Say something...")
            try:
                recognizer.adjust_for_ambient_noise(source, duration=1)  # longer duration
            except Exception as e:
                print("?? Warning: could not adjust for ambient noise:", e)

            try:
                audio = recognizer.listen(source, timeout=10, phrase_time_limit=15)
            except sr.WaitTimeoutError:
                print("? Timeout: no speech detected.")
                continue
            except Exception as e:
                print("? Microphone listening error:", e)
                continue

        # Recognize speech
        try:
            text = recognizer.recognize_google(audio)
            print("?? You said:", text)
        except sr.UnknownValueError:
            print("? Could not understand audio.")
            continue
        except sr.RequestError as e:
            print(f"? Could not request results from Google Speech Recognition service; {e}")
            continue

        # Get chatbot response
        reply = chatbot_response(text)
        print("?? Bot reply:", reply)
        speak(reply)

    except KeyboardInterrupt:
        print("\n?? Exiting chatbot...")
        break
    except Exception as e:
        print("? Unexpected error:", e)
        continue
