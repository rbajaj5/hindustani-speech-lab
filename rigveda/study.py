"""Book 1 only. Run from the repo root. Local inputs live under private/."""

import argparse
import csv
import hashlib
import json
import math
import re
import urllib.request
import wave
import xml.etree.ElementTree as ET
from pathlib import Path

V = "d3eb8af7324338161520d2d35eae8f7e985a19a5"
A = "e5cb541805abb68e22e7d2345d30c7243c4c003c"
ARCHIVE = f"https://huggingface.co/datasets/sanganaka/Vedavani-Dataset/resolve/{A}"
TEXT = f"https://raw.githubusercontent.com/VedaWebProject/vedaweb-data/{V}/rigveda/TEI/rv_book_01.tei"
CACHE = Path("private")
HERE = Path(__file__).parent
TEI = CACHE / ("vedaweb-rv01-" + V[:7] + ".tei")
XMLID = "{http://www.w3.org/XML/1998/namespace}id"
# Stanza, Eichler line, split, batch, recording ID, approximate phrase windows
# in seconds. Windows chosen by listening, not forced alignment or model outputs.
SAMPLES = [
    ("001_03", "a", "train", 3, "001_0006", [(4.08, 6.36)]),
    ("001_07", "a", "train", 3, "001_0014", [(1.64, 3.20)]),
    ("031_07", "a", "test", 3, "002_0226", [(5.00, 6.76)]),
    ("034_07", "a", "train", 3, "002_0324", [(2.24, 3.43)]),
    ("089_01", "c", "train", 4, "005_0111", [(6.02, 7.60)]),
    ("123_04", "a", "train", 4, "007_0247", [(3.55, 4.71)]),
    ("136_03", "a", "validation", 4, "008_0174", [(5.70, 6.94), (8.60, 10.14)]),
]


def source(batch, suffix):
    return f"{ARCHIVE}/AudioFiles/batch_{batch}/Rigvedha_{suffix}.wav"


def fetch():
    CACHE.mkdir(exist_ok=True)
    links = {TEI: TEXT}
    for _, _, split, batch, suffix, _ in SAMPLES:
        links[CACHE / f"vedavani-{split}.csv"] = f"{ARCHIVE}/{split}.csv"
        links[CACHE / f"Rigvedha_{suffix}.wav"] = source(batch, suffix)
    for path, link in links.items():
        if not path.exists():
            with urllib.request.urlopen(link, timeout=90) as response:
                data = response.read()
            with path.open("xb") as fp:
                fp.write(data)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def normalized(s):
    # Remove whitespace and Vedic accent marks only. Do not fold consonants or vowels.
    return re.sub(r"[\s\u0951\u0952]", "", s)


def align():
    if (
        digest(TEI)
        != "c5c18d89a415ea16917f0f63616ee9fff7e32c4828b67f1e7647d2d023bc984c"
    ):
        raise ValueError("Unexpected Book 1 file")
    by_id = {}
    hits = []
    for _, elem in ET.iterparse(TEI):
        key = elem.get(XMLID, "")
        if elem.tag.endswith("}l") and elem.text and key:
            by_id[key] = elem.text
            if "_vnh_" in key and "divé-dive" in elem.text:
                hits.append(key)
        elem.clear()
    rows = []
    for stanza, line, split, batch, suffix, times in SAMPLES:
        name = f"Rigvedha_{suffix}.wav"
        path = CACHE / name
        with (CACHE / f"vedavani-{split}.csv").open(encoding="utf-8-sig") as f:
            (rec,) = [r for r in csv.DictReader(f) if r["audio_file"] == name]
        base = f"b01_h{stanza}"
        key = f"{base}_eichler_{line}"
        phrases = [k for k in hits if k.startswith(base + "_")]
        russian = [
            k
            for k, v in by_id.items()
            if k.startswith(base + "_elizarenkova_")
            and re.search("изо дня в день|день за днем", v.lower())
        ]
        if (
            normalized(by_id[key]) != normalized(rec["text"])
            or len(phrases) != len(times)
            or len(russian) != len(times)
            or normalized(rec["text"]).count("दिवेदिवे") != len(times)
        ):
            raise ValueError(f"Unmatched source at {base}")
        with wave.open(str(path)) as w:
            if w.getparams()[:3] != (1, 2, 16000):
                raise ValueError("Expected mono 16-bit 16 kHz")
            duration = w.getnframes() / 16000
            if not math.isclose(duration, float(rec["length"]), abs_tol=0.001):
                raise ValueError(name)
        for start, end in times:
            if not (0 <= start < end <= duration):
                raise ValueError("Window out of bounds")
        rows.append(
            {
                "stanza": base,
                "line": key,
                "vnh": phrases,
                "russian": russian,
                "recording": source(batch, suffix),
                "split": split,
                "file": name,
                "sha256": digest(path),
                "seconds": duration,
                "windows_s": times,
            }
        )
    if [p for r in rows for p in r["vnh"]] != hits:
        raise ValueError("Unaccounted matching line")
    return rows


def replay(history, policy, same_audio, proof):
    """Evaluate the second delivery. Ground truth is used only to score the action."""
    if policy == "same_words":
        return "suppress"
    if policy == "waveform":
        return "suppress" if same_audio else "play"
    if policy != "queue":
        raise ValueError(policy)
    # Pending receipts may arrive up to 300 ms after payload. Without one, defer.
    if proof is None or proof["delay_ms"] > 300:
        return "defer"
    return "suppress" if proof["key"] == history else "play"


def run(rows, device):
    import torch
    import torch.nn.functional as F

    windows = {}
    for row in rows:
        with wave.open(str(CACHE / row["file"])) as w:
            audio = torch.frombuffer(
                bytearray(w.readframes(w.getnframes())), dtype=torch.int16
            )
        for key, (start, end) in zip(row["vnh"], row["windows_s"], strict=True):
            windows[key] = (
                audio[round(16000 * start) : round(16000 * end)].float().to(device)
            )
    keys = list(windows)
    x = torch.stack(
        [
            F.interpolate(
                x[None, None], size=16000, mode="linear", align_corners=False
            )[0, 0]
            for x in windows.values()
        ]
    )
    x = F.normalize(x.double() - x.double().mean(1, keepdim=True))
    if not torch.isfinite(x).all() or torch.any(x.norm(dim=1) < 0.99):
        raise ValueError("Invalid recording")
    cpu = x.cpu()
    sims = x @ x.T
    if not torch.allclose(cpu @ cpu.T, sims.cpu(), atol=1e-9, rtol=0):
        raise ValueError("CPU and GPU similarity disagree")
    trials = []
    for i, first in enumerate(keys):
        for kind, j, second in [
            ("different_position", (i + 1) % len(keys), keys[(i + 1) % len(keys)]),
            ("authorized_replay", i, first + "/new-reading"),
            ("retry", i, first),
        ]:
            correct = "suppress" if first == second else "play"
            score = sims[i, j].item()
            for mode, proof in [
                ("intact", {"key": second, "delay_ms": 120}),
                ("missing", None),
                ("late", {"key": second, "delay_ms": 450}),
                (
                    "mislabelled",
                    {
                        "key": first if first != second else first + "/new-reading",
                        "delay_ms": 120,
                    },
                ),
            ]:
                actions = {
                    p: replay(first, p, score >= 0.999, proof)
                    for p in ("same_words", "waveform", "queue")
                }
                trials.append(
                    {
                        "first": first,
                        "second_audio": keys[j],
                        "kind": kind,
                        "mode": mode,
                        "proof": proof,
                        "cosine": round(score, 8),
                        "required": correct,
                        "actions": actions,
                    }
                )
    totals = {}
    for mode in sorted({r["mode"] for r in trials}):
        group = [r for r in trials if r["mode"] == mode]
        totals[mode] = {}
        for p in group[0]["actions"]:
            totals[mode][p] = {
                "correct": sum(r["actions"][p] == r["required"] for r in group),
                "withheld": sum(r["actions"][p] == "defer" for r in group),
                "lost_readings": sum(
                    r["actions"][p] == "suppress" and r["required"] == "play"
                    for r in group
                ),
                "duplicate_plays": sum(
                    r["actions"][p] == "play" and r["required"] == "suppress"
                    for r in group
                ),
            }
    return {"totals": totals, "trials": trials}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--fetch", action="store_true")
    ap.add_argument("--device", choices=("cuda", "cpu"), default="cpu")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args()
    if a.fetch:
        fetch()
    rows = align()
    out = HERE / "results.json"
    if out.exists() and json.loads(out.read_text("utf8"))["recordings"] != json.loads(
        json.dumps(rows)
    ):
        raise ValueError("Changed clip, edition or alignment")
    import torch

    result = run(rows, a.device)
    if a.write:
        with out.open("x", encoding="utf8", newline="\n") as f:
            json.dump(
                dict(
                    edition=TEXT,
                    recordings=rows,
                    device=torch.cuda.get_device_name()
                    if a.device == "cuda"
                    else "cpu",
                    torch=str(torch.__version__),
                    **result,
                ),
                f,
                indent=2,
                ensure_ascii=False,
            )
            f.write("\n")
    else:
        data = json.loads(out.read_text("utf8"))
        if data["totals"] != result["totals"]:
            raise ValueError("Totals differ")
        # Float32 resampling differs by a few ulps; no tolerance on decisions.
        for old, new in zip(data["trials"], result["trials"], strict=True):
            if abs(old["cosine"] - new["cosine"]) > 1e-6 or old != dict(
                new, cosine=old["cosine"]
            ):
                raise ValueError("Trial differs")
    print(json.dumps(result["totals"], indent=2))


if __name__ == "__main__":
    main()
