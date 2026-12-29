"""Synthesize only English commentary using local Kokoro. Never recreate study audio."""
import sys
import wave
import hashlib
from pathlib import Path

VOICE="af_heart"
RATE="1.0"
import os
WORK=Path("private/film")
ASSETS=Path(os.environ.get("URDU_ASSETS","models/film"))
LINES={
    "open": "When a listener hears the wrong message, there are two questions to ask. Did the translator change its meaning? Or was the message already out of date?",
    "setup": "Listen to four excerpts from two Urdu talks recorded in India. The voices are real. The order changes and delays we'll test are simulated.",
    "hyd": "First, Hyderabad. Listen for the word for father.",
    "role": "One father of all people became a claim that all people are fathers. Our meaning check withheld this clip. Listen to another line from the same talk.",
    "pass": "Here the English translation matched our reference. The clip was eligible for playback.",
    "lko": "Now, Lucknow. Listen to the question.",
    "teach": "What did you teach us became Did you teach me. Both the question and the pronoun changed. Compare the next line.",
    "house": "This time the model kept the question intact. In all, four of the eight clips passed. That's a check against two English choices, not a guarantee of accuracy.",
    "switch": "Now imagine an editor choosing which excerpt to play. The editor switches from a passage about the prophets to the question about the house. That's our simulated update, not a correction by the speaker.",
    "clock": "Both players wait one point two seconds once a clip is ready. Watch what happens when a notice arrives during that wait.",
    "notice": "The notice arrives. The timer starts the old clip anyway. The queue cancels that start.",
    "extra": "The replacement arrives and passes the same wait. The queue starts the requested clip about two and a half seconds later than the timer started the old one.",
    "study": "We translated on a laptop G P U and replayed every possible pair within each talk. That gives twelve thousand, two hundred and eighty eight routine schedules, from just eight clips.",
    "effect": "Checking the queue prevented thirteen hundred and twelve stale starts. What did listeners get instead?",
    "split": "Three hundred and eighty six times, they got the final requested option. More often, nine hundred and twenty six times, nothing played by the deadline.",
    "loss": "What if every replacement goes missing? The queue still blocks old messages, but delivers no extra final matches.",
    "end": "So the queue can protect a listener from an outdated choice. It can't fix a mistranslation. And when a replacement is missing, the listener needs to know why the player went quiet."
}

def file(key):
    h=hashlib.sha256((VOICE+RATE+LINES[key]).encode()).hexdigest()[:10]
    return WORK/f"{key}-{h}.wav"

def main():
    os.environ['ONNX_PROVIDER']='CPUExecutionProvider'
    import numpy as np
    from kokoro_onnx import Kokoro
    engine=Kokoro(str(ASSETS/"kokoro-v1.0.onnx"),str(ASSETS/"voices-v1.0.bin"))
    WORK.mkdir(parents=True,exist_ok=True)
    for name,text in LINES.items():
        path=file(name)
        if path.exists() and path.stat().st_size>1000:
            continue
        samples,sr=engine.create(text,voice=VOICE,speed=float(RATE),lang="en-us")
        assert sr==24000 and len(samples)>sr and np.isfinite(samples).all()
        with wave.open(str(path),"wb") as w:
            w.setparams((1,2,sr,0,"NONE","not compressed"))
            w.writeframes((np.clip(samples,-1,1)*32767).astype("<i2").tobytes())
        print(name,len(samples)/sr,flush=True)

if __name__=="__main__":
    main()
