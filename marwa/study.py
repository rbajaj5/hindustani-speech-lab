"""Raag Marwa Hindi text controls. Run from the lab root with python -m marwa.study."""
import argparse
import json
import os
from pathlib import Path
from unittest.mock import patch

from replay import select


def controls():
    options = ("Does Meera sing only Marwa?", "Is Meera the only one who sings Marwa?")
    yield "roman", "focus", options, (
        "Kya Meera sirf Marwa gaati hai?", "Kya sirf Meera Marwa gaati hai?")
    yield "devanagari", "focus", options, (
        "क्या मीरा सिर्फ़ मारवा गाती है?", "क्या सिर्फ़ मीरा मारवा गाती है?")
    options = ("Meera sings Marwa.", "What do you mean by ‘Meera sings Marwa’?")
    yield "roman", "echo", options, (
        "Meera Marwa gaati hai.", "‘Meera Marwa gaati hai’ se aapka kya matlab hai?")
    yield "devanagari", "echo", options, (
        "मीरा मारवा गाती है।", "‘मीरा मारवा गाती है’ से आपका क्या मतलब है?")
    options = ("Does Meera sing only Raag Marwa?",
               "Is Meera the only one who sings Raag Marwa?")
    yield "roman_raag", "focus", options, (
        "Kya Meera sirf Raag Marwa gaati hai?", "Kya sirf Meera Raag Marwa gaati hai?")
    yield "devanagari_raag", "focus", options, (
        "क्या मीरा सिर्फ़ राग मारवा गाती है?", "क्या सिर्फ़ मीरा राग मारवा गाती है?")
    options = ("Meera sings Raag Marwa.", "What do you mean by ‘Meera sings Raag Marwa’?")
    yield "roman_raag", "echo", options, (
        "Meera Raag Marwa gaati hai.", "‘Meera Raag Marwa gaati hai’ se aapka kya matlab hai?")
    yield "devanagari_raag", "echo", options, (
        "मीरा राग मारवा गाती है।", "‘मीरा राग मारवा गाती है’ से आपका क्या मतलब है?")


def replay_cases():
    """Recalculate the four synthetic receipts for a span previously delivered as A."""
    records = []
    for case, key, delay in (
        ("new turn", "B", 120), ("retry", "A", 120),
        ("missing", None, None), ("late", "B", 450),
    ):
        proof = None if key is None else {"key": key, "delay_ms": delay}
        if proof is None or delay > 300:
            queue = "defer"
        else:
            queue = "suppress" if key == "A" else "play"
        # All four examples repeat exactly the same words.
        records.append(dict(case=case, proof=proof, same_words="suppress", queue=queue))
    return records


def translate(models, out):
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
                      HF_HUB_DISABLE_PROGRESS_BARS="1")
    import inference
    # The shared runner obtains both source sentences and option pairs from cases().
    with patch.object(inference, "cases", controls):
        inference.run(models, out)
    rows = json.loads((out / "translations.json").read_text(encoding="utf8"))
    options = {(s, t): opts for s, t, opts, _ in controls()}
    for row in rows:
        row["options"] = options[row["track"], row["topic"]]
        row["choice"] = select(row["scores"], row["eos"])
        print(row["track"], row["topic"], row["version"], row["translation"],
              "choice", row["choice"], flush=True)
    return rows


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--models", type=Path, required=True, help="Local model directory")
    ap.add_argument("--out", type=Path, required=True, help="New directory for this run")
    args = ap.parse_args()
    rows = translate(args.models, args.out)
    with (args.out / "controls.json").open("x", encoding="utf8", newline="\n") as file:
        json.dump(dict(replay=replay_cases(), text=rows), file, ensure_ascii=False, indent=2)
        file.write("\n")
