"""LINO voice assistant (November 2025).

Listens in Tunisian Arabic with Vosk, waits for 1.5 s of silence, sends the
sentence to openai/gpt-oss-120b on Groq (OpenAI-compatible Responses API) with a
short system prompt, and speaks the answer with gTTS + pygame.

Setup: see README.md (GROQ_API_KEY and the Vosk model).
"""
import os
import json
import queue
import sounddevice as sd
from vosk import Model, KaldiRecognizer
from openai import OpenAI
import arabic_reshaper
from bidi.algorithm import get_display
from gtts import gTTS
import tempfile
import pygame
import time
# ===============================
# CONFIG
# ===============================
listening = True       # controls mic activity


SILENCE_LIMIT = 1.5   # seconds of silence before sending
last_speech_time = time.time()
silence_started = None
buffered_text = ""

MODEL_PATH = os.environ.get("VOSK_MODEL", "vosk-model-ar-tn-0.1-linto")

client = OpenAI(
    api_key=os.environ["GROQ_API_KEY"],  # export GROQ_API_KEY=... (never commit the key)
    base_url="https://api.groq.com/openai/v1",
)

# ===============================
# INIT
# ===============================
if not os.path.isdir(MODEL_PATH):
    raise FileNotFoundError(f"Model not found at: {MODEL_PATH}")

model = Model(MODEL_PATH)
rec = KaldiRecognizer(model, 16000)
q = queue.Queue()

def callback(indata, frames, time, status):
    if status:
        print(status)
    q.put(bytes(indata))

def speak(text, lang="ar"):
    global listening
    listening = False  # 🔇 stop listening while speaking
    try:
        tts = gTTS(text, lang=lang)
        with tempfile.NamedTemporaryFile(delete=True) as fp:
            mp3_path = f"{fp.name}.mp3"
            tts.save(mp3_path)
            pygame.mixer.init()
            pygame.mixer.music.load(mp3_path)
            pygame.mixer.music.play()
            while pygame.mixer.music.get_busy():
                pass
    except Exception as e:
        print(f"🔈 TTS error: {e}")
    finally:
        listening = True  # 🎙️ resume listening 
# ===============================
# MAIN LOOP
# ===============================
with sd.RawInputStream(samplerate=16000, blocksize=4000,
                       dtype='int16', channels=1, callback=callback):
    print("🎙️ Speak now…")

    last_speech_time = time.time()
    buffered_text = ""

    while True:
        if not listening:
            time.sleep(0.1)
            continue

        data = q.get()
        if rec.AcceptWaveform(data):
            text = json.loads(rec.Result()).get("text", "").strip()

            if text:
                buffered_text += " " + text
                last_speech_time = time.time()

        else:
            # Check partial speech in real time
            partial = json.loads(rec.PartialResult()).get("partial", "").strip()
            if partial:
                last_speech_time = time.time()
                reshaped = arabic_reshaper.reshape(partial)
                rtl_partial = get_display(reshaped)
                print(f"\r🔄 {rtl_partial}", end="", flush=True)

        # Check if user stopped talking
        if buffered_text and (time.time() - last_speech_time > SILENCE_LIMIT):
            # User finished speaking
            final_text = buffered_text.strip()
            buffered_text = ""
            reshaped = arabic_reshaper.reshape(final_text)
            rtl_text = get_display(reshaped)
            print(f"\n🗣️ You said: {rtl_text}")

            # ==== Send to Groq ====
            try:
                response = client.responses.create(
                    model="openai/gpt-oss-120b",
                    input=[
                        {
                            "role": "system",
                            "content": (
                                "You are an indoor robot helper. "
                                "You are a concise assistant. "
                                "Always reply in the shortest form possible. "
                                "Avoid unnecessary words."
                                "answer only in arabic or derja if u could. "
                                "You are named LINO . "
                                "if i tell u 'go sleep' dont speak ."
                            ),
                        },
                        {"role": "user", "content": final_text}
                    ]
                )
                answer = response.output_text.strip()
                print(f"🤖 GPT reply: {answer}")

                # ==== Voice output ====
                tts = gTTS(answer, lang="ar")
                with tempfile.NamedTemporaryFile(delete=True) as fp:
                    tts.save(f"{fp.name}.mp3")
                    pygame.mixer.init()
                    pygame.mixer.music.load(f"{fp.name}.mp3")
                    pygame.mixer.music.play()
                    while pygame.mixer.music.get_busy():
                        pass

            except Exception as e:
                print(f"❌ API Error: {e}")
        else:
            # Optional: show live partial result
            partial = json.loads(rec.PartialResult()).get("partial", "")
            if partial:
                reshaped = arabic_reshaper.reshape(partial)
                rtl_partial = get_display(reshaped)
                print(f"\r🔄 {rtl_partial}", end="", flush=True)
