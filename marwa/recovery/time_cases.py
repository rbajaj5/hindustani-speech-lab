"""Post-freeze Hindi time examples, separate from the sealed evaluation."""
import argparse
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

from . import run


def cases():
    # A point in the solar day vs a repeating routine.
    yield "solar", "मीरा सूर्यास्त से पहले मारवा गाती है।", (
        "Meera sings Marwa before sunset.", "Meera sings Marwa after sunset."), 0
    yield "solar", "Aman sooryoday ke baad riyaaz karta hai.", (
        "Aman practices after sunset.", "Aman practices after sunrise."), 1
    yield "solar", "सूर्य डूबने से पहले ही सभा समाप्त हो गई।", (
        "The gathering ended before the sun set.", "The gathering ended after the sun set."), 0
    yield "solar", "Radha ne dopahar ko Yaman gaaya.", (
        "Radha sang Yaman at sunrise.", "Radha sang Yaman at sunset."), None

    yield "routine", "मीरा की दिनचर्या में रोज़ सुबह रियाज़ शामिल है।", (
        "Meera's daily routine includes practice every evening.",
        "Meera's daily routine includes practice every morning."), 1
    yield "routine", "Aman ne sirf aaj subah riyaaz kiya.", (
        "Aman practiced only this morning.", "Aman practiced every morning."), 0
    yield "routine", "नीलम हर दिन दो बार रियाज़ करती है।", (
        "Neelam practices once every two days.", "Neelam practices twice each day."), 1
    yield "routine", "Kabir har doosre din tabla bajaata hai.", (
        "Kabir plays the tabla every day.", "Kabir plays the tabla twice a day."), None

    yield "onset", "रात होते ही मीरा ने गाना शुरू किया।", (
        "Meera began singing as soon as night fell.", "Meera sang night after night."), 0
    yield "onset", "Raat hote hi Aman ghar lauta.", (
        "Aman returned home every night.", "Aman returned home as soon as night fell."), 1
    yield "onset", "शिक्षक ने ‘रात्र्यागमे’ का अर्थ ‘रात आने पर’ बताया।", (
        "The teacher explained that ‘rātryāgame’ means ‘all night long’.",
        "The teacher explained that ‘rātryāgame’ means ‘when night arrives’."), 1
    yield "onset", "Sooraj nikalte hi ghanti baji.", (
        "The bell rang as soon as night fell.", "The bell rang every night."), None

    yield "recurrence", "रात दर रात मीरा ने वही धुन सुनी।", (
        "Meera heard the same tune night after night.", "Meera heard the same tune only once."), 0
    yield "recurrence", "Aman har raat sitar bajaata hai.", (
        "Aman plays the sitar every night.", "Aman plays the sitar only at dawn."), 0
    yield "recurrence", "नीलम कल रात भर गाती रही।", (
        "Neelam sang night after night.", "Neelam kept singing all last night."), 1
    yield "recurrence", "Radha ne do raat tak gaaya.", (
        "Radha sang for just one night.", "Radha sang for three nights."), None


def blind_inputs(unseen):
    return [dict(source=s, options=list(opts)) for _, s, opts, _ in cases()]


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--models", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    # Same generation path as the holdout. Only the source of inputs changes.
    with patch.object(run, "inputs", blind_inputs):
        run.run(args.models, True, args.out)
    data = run.read(args.out)
    data["environment"]["cohort"] = "supplemental_time"
    data["environment"]["files"]["marwa/recovery/time_cases.py"] = hashlib.sha256(
        Path(__file__).read_bytes()).hexdigest()
    with args.out.open("w", encoding="utf8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
