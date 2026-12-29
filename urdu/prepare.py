"""Fetch two archive items and make mono, 16 kHz excerpts for speech.run."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path
from urllib.parse import quote
import wave

from inference import sha
from speech import save

HERE = Path(__file__).resolve().parent
PRIVATE = Path("private/urdu")
SOURCES = {
    "HYD": ("Hyderabad", "AllahKiNafarmaniAurUsKeSangeenAsrat",
            "b811b78483c643c2875739649ca1a5d1855057d5", "mark"),
    "LKO": ("Lucknow", "ApniAwladKeImanKiFikrKijiye25.05.93ShbinaMadrasaKaQeyamKeMawqePerLucknow",
            "d5b6ebb3d0d6f5dd869231b968c092eae8de6ec2", "zero"),
}


def fetch():
    import requests
    PRIVATE.mkdir(exist_ok=True, parents=True)
    for key, (city, item, checksum, mark) in SOURCES.items():
        dest = PRIVATE / f"{key}.mp3"
        if not dest.exists():
            r = requests.get(f"https://archive.org/metadata/{item}", timeout=45)
            r.raise_for_status()
            record = r.json()
            meta = record["metadata"]
            if not (meta["language"] == "urd" and city in meta["description"]
                    and meta["licenseurl"].endswith(f"publicdomain/{mark}/1.0/")):
                raise ValueError("Review changed archive metadata")
            (asset,) = [f for f in record["files"] if f.get("sha1") == checksum]
            url = f"https://archive.org/download/{item}/" + quote(asset["name"])
            r = requests.get(url, timeout=95)
            r.raise_for_status()
            if hashlib.sha1(r.content).hexdigest() != checksum:
                raise ValueError("Archive checksum mismatch")
            dest.write_bytes(r.content)
        print(city, sha(dest), flush=True)


def split():
    out = []
    for key, (city, item, checksum, mark) in SOURCES.items():
        audio = PRIVATE / f"{key}.mp3"
        if hashlib.sha1(audio.read_bytes()).hexdigest() != checksum:
            raise ValueError("Source does not match archive")
        for case in json.loads((HERE / "cuts.json").read_text("utf8"))[key]:
            start, end = case["seconds"]
            wav = PRIVATE / (key + case["id"] + ".wav")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(audio), "-ss", str(start),
                            "-t", str(end-start), "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le",
                            str(wav)], check=True)
            with wave.open(str(wav)) as f:
                assert abs(f.getnframes()/16000 - (end-start)) < .005
            out.append(dict(**case, city=city, archive=item, source_sha256=sha(audio),
                            file=wav.name, sha256=sha(wav)))
    save(PRIVATE/"manifest.json", dict(items=out))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--fetch", action="store_true")
    if p.parse_args().fetch:
        fetch()
    else:
        split()
