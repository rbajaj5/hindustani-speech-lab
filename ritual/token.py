"""Make one synthetic pronunciation for both histories. No archival speech."""
from pathlib import Path
import hashlib
import os
import wave

WORD = "विनश्यति"
VOICE = "hf_alpha"
PHONES = "ʋinɐʃjɐti"
SPEED = 0.88
SAMPLE = Path(__file__).parent / "vinashyati.wav"


def make(path):
    import numpy as np
    from urdu.voice import ASSETS
    os.environ["ONNX_PROVIDER"] = "CPUExecutionProvider"
    from kokoro_onnx import Kokoro
    net = Kokoro(str(ASSETS/"kokoro-v1.0.onnx"), str(ASSETS/"voices-v1.0.bin"))
    print("Phonemes:", net.tokenizer.known(PHONES))
    x, sr = net.create(PHONES, voice=VOICE, speed=SPEED, is_phonemes=True)
    assert sr == 24000 and np.isfinite(x).all() and .25 < len(x)/sr < 2
    with wave.open(str(path), "wb") as f:
        f.setparams((1, 2, sr, 0, "NONE", "not compressed"))
        f.writeframes((np.clip(x,-1,1)*32767).astype("<i2").tobytes())
    print(path, len(x)/sr, hashlib.sha256(path.read_bytes()).hexdigest())


if __name__ == "__main__":
    import sys
    make(Path(sys.argv[1]) if sys.argv[1:] and sys.argv[1] else SAMPLE)
