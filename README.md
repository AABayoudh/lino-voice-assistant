# AI companion robot: voice pipeline

Voice assistant work for my companion robot: speech recognition in Tunisian Arabic, answers from a large language model, and spoken replies. The assistant is called **LINO**.

> **What is and isn't here.** This repository holds the voice-pipeline scripts that survived (April and November 2025). The later robot code (Raspberry Pi 4 with wake word and multilingual speech, sending motion commands over MQTT to an ESP32 drive base) is not in this backup and was lost.

## Pipeline

```mermaid
flowchart LR
    MIC[Microphone<br/>16 kHz mono] --> VOSK[Vosk<br/>Tunisian Arabic model]
    VOSK -- partial text --> TERM[Terminal, RTL display]
    VOSK -- "final text after 1.5 s silence" --> LLM[gpt-oss-120b on Groq<br/>short-answer system prompt]
    LLM --> TTS[gTTS, Arabic] --> SPK[Speaker via pygame]
```

1. **Listen.** `sounddevice` streams 16 kHz audio into a queue; Vosk with the LinTO Tunisian Arabic model (`vosk-model-ar-tn-0.1-linto`) produces partial and final text.
2. **Detect end of sentence.** Final results are buffered; after 1.5 s without speech the buffered sentence is sent.
3. **Think.** The sentence goes to `openai/gpt-oss-120b` on Groq through the OpenAI-compatible Responses API. The system prompt keeps answers very short, in Arabic or Tunisian dialect, and tells the model its name is LINO.
4. **Speak.** The reply is turned into speech with gTTS and played with pygame.

Arabic text is reshaped (`arabic-reshaper` + `python-bidi`) so it reads correctly right-to-left in the terminal.

## Files

| File | What it does |
|---|---|
| `voice/vosk_stream_test.py` | First streaming test (April 2025): live partial and final transcription with any Vosk model. |
| `voice/vosk_tunisian_stream.py` | Same loop with the Tunisian Arabic model and right-to-left display (November 2025). |
| `voice/lino_assistant.py` | Full LINO loop: listen → end-of-sentence detection → Groq → gTTS (November 2025). |

## Run it

```bash
pip install -r requirements.txt
# Download and unzip the Vosk model next to the scripts:
#   vosk-model-ar-tn-0.1-linto from https://alphacephei.com/vosk/models
export GROQ_API_KEY=your-groq-api-key        # never commit it
export VOSK_MODEL=vosk-model-ar-tn-0.1-linto  # optional, this is the default
python voice/lino_assistant.py
```

## Known issues in these scripts

- The main loop plays the answer directly instead of calling the `speak()` helper, so the microphone is not muted during playback and the robot can hear itself. Calling `speak()` and emptying the audio queue afterwards fixes it.
- gTTS needs an internet connection; an offline engine (espeak-ng or Piper) would make the robot work without Wi-Fi.
- These scripts have no wake word: the assistant answers everything it hears.

## Author

Amen Allah Bayoudh, embedded systems and robotics engineering student (ISI Ariana, Tunisia).
