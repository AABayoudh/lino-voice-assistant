"""First Vosk streaming test (April 2025, ISET AI Challenge): live partial and final transcription from the microphone."""
import json, os, queue, sounddevice as sd
from vosk import Model, KaldiRecognizer

model = Model(os.environ.get("VOSK_MODEL", "vosk-model-small-en-us-0.15"))  # extracted model folder
rec   = KaldiRecognizer(model, 16000)       # same sample rate as your mic
q     = queue.Queue()

# Stream mic -> queue
def callback(indata, frames, time, status):
    if status: print(status)
    q.put(bytes(indata))

with sd.RawInputStream(samplerate=16000, blocksize=4000,
                       dtype='int16', channels=1, callback=callback):
    print("🎙️ Speak now…")
    partial = ""
    while True:
        data = q.get()
        if rec.AcceptWaveform(data):
            # Final result: clear line & print full text
            final = json.loads(rec.Result()).get("text", "")
            print(f"\r📝 {final}{' ' * 20}")
        else:
            # Intermediate: overwrite with partial text
            new_part = json.loads(rec.PartialResult()).get("partial", "")
            if new_part != partial:
                partial = new_part
                print(f"\r🔄 {partial}", end="", flush=True)
