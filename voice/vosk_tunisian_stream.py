"""Real-time Tunisian Arabic transcription with Vosk; Arabic text is reshaped for right-to-left display in the terminal (Nov 2025)."""
import json
import queue
import os
from vosk import Model, KaldiRecognizer
import sounddevice as sd
import arabic_reshaper
from bidi.algorithm import get_display

# 1. Verify model path
model_path = os.environ.get("VOSK_MODEL", "vosk-model-ar-tn-0.1-linto")
if not os.path.isdir(model_path):
    raise FileNotFoundError(f"Model not found at: {model_path}")

# 2. Initialize Vosk
model = Model(model_path)
rec   = KaldiRecognizer(model, 16000)

# 3. Audio stream setup
q = queue.Queue()
def callback(indata, frames, time, status):
    if status: print(status)
    q.put(bytes(indata))

# 4. Real-time loop
with sd.RawInputStream(samplerate=16000, blocksize=4000,
                       dtype='int16', channels=1, callback=callback):
    print("🎙️ Speak now…")
    partial_text = ""
    while True:
        data = q.get()
        if rec.AcceptWaveform(data):
            # Final result
            full = json.loads(rec.Result()).get("text", "")
            if full:
                reshaped  = arabic_reshaper.reshape(full)
                rtl_final = get_display(reshaped)
                print(f"\r📝 {rtl_final}{' ' * 20}")
        else:
            # Partial result
            current = json.loads(rec.PartialResult()).get("partial", "")
            if current != partial_text:
                partial_text = current
                reshaped    = arabic_reshaper.reshape(partial_text)
                rtl_partial = get_display(reshaped)
                print(f"\r🔄 {rtl_partial}", end="", flush=True)