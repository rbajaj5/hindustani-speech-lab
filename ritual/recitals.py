"""Fetch only the selected, CC BY 4.0 Su-srota spoken examples. See HUMAN.md."""
import hashlib
import json
from pathlib import Path
import wave
from urllib.parse import urlparse

DATASET = "prathoshap/sushrota-sanskrit-asr-data"
REVISION = "9ea73b50734901a5fabbb98233e062a05d1b71f0"
DIRECTORY = Path(__file__).parent/"recitals"
# Full records, no extraction or forced alignment at download.
ROWS = {"train": [662,1733,3352,1079,1619,1839,1861,3296,4023,5109],
        "in_the_wild_test": [273]}


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fetch():
    import requests
    DIRECTORY.mkdir(exist_ok=True)
    manifest = []
    for split,indices in ROWS.items():
        for index in indices:
            r = requests.get("https://datasets-server.huggingface.co/rows",
                params=dict(dataset=DATASET,config="default",split=split,offset=index,length=1),timeout=35)
            r.raise_for_status()
            item = r.json()["rows"][0]
            row = item["row"]
            assert item["row_idx"]==index and row["source"] in {"recitation_corpus","scholar","flywheel"}
            url = row["audio"][0]["src"]
            path = urlparse(url)
            assert path.scheme=="https" and path.hostname=="datasets-server.huggingface.co"
            assert f"/{DATASET}/--/{REVISION}/--/default/{split}/{index}/" in path.path
            dest = DIRECTORY/f"{split}_{index}.wav"
            if not dest.exists():
                audio = requests.get(url,timeout=35)
                audio.raise_for_status()
                assert audio.content.startswith(b"RIFF") and len(audio.content)<2_000_000
                dest.write_bytes(audio.content)
            with wave.open(str(dest)) as f:
                assert f.getparams()[:3]==(1,2,16000)
                n = f.getnframes()
            print(index,n/16000,row["source"],row["text"][:120],flush=True)
            manifest.append(dict(file=dest.name,split=split,index=index,source=row["source"],
                                transcript=row["text"],samples=n,sha256=digest(dest)))
    data = dict(dataset=DATASET,revision=REVISION,license="CC-BY-4.0",items=manifest)
    output = DIRECTORY/"manifest.json"
    if output.exists():
        assert json.loads(output.read_text("utf8"))==data
    else:
        output.write_bytes((json.dumps(data,ensure_ascii=False,indent=2)+"\n").encode())


if __name__=="__main__":
    fetch()
