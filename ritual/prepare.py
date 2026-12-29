"""Local-only: supply the four MP3s listed in cuts.json under private/ritual."""
import argparse
import json
import hashlib
import subprocess
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRIVATE = Path("private/ritual")


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def prepare(folder):
    rows = []
    for talk in json.loads((HERE/"cuts.json").read_text("utf8")):
        path = folder/talk["file"]
        assert sha(path)==talk["source_sha256"], path
        for clip in talk["cuts"]:
            dest=folder/(clip["id"]+".wav")
            duration=clip["end"]-clip["start"]
            subprocess.run(["ffmpeg","-v","error","-y","-i",str(path),"-ss",str(clip["start"]),
                            "-t",str(duration),"-ar","16000","-ac","1","-c:a","pcm_s16le",str(dest)],check=True)
            with wave.open(str(dest)) as w:
                assert abs(w.getnframes()/16000-duration)<.005
            rows.append(dict(file=dest.name,sha256=sha(dest),talk=talk["name"],**clip))
    (folder/"manifest.json").write_bytes((json.dumps({"items":rows},indent=2)+"\n").encode())


if __name__ == "__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--folder",default=PRIVATE,type=Path)
    prepare(ap.parse_args().folder)
