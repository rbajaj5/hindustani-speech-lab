"""Replay every release and comparison in the glossary experiment without CUDA."""
import argparse
from collections import Counter, defaultdict
import csv
import io
from pathlib import Path
from unittest.mock import patch

from ..recovery.report import swapped
from ..recovery.selection import balanced
from ..transfer import report as old
from ..transfer.policy import checks, preferred
from .alignment import matches
from .fresh import HERE, SEAL
from .hints import glossary
from .policy import decide, previous

FROZEN = {
    "alignment.py": "ebc35134646978d4797509a583a94c88c4009ec2155838922b4f5a1046dc2815",
    "fresh.py": "321b318bbd95ebcf469337fbd5001bcaccbc5540ad8a9d64f0feb32d4118911b",
    "gpu.py": "f57e7021642eb539eef3996e5f4fda3e6c09f8c72c0ba92a414248785118d168",
    "hints.py": "bd5840b22df4cc6a241d999af65f8a2d1cd923e5a428b3787e90a9a233bb4553",
    "policy.py": "8e58f73653e48f5f81f65d5dfaaf97982bc848a868e04413fa33d2672d9caa68",
    "PLAN.md": "4ed10f992337792c875479f0d923ab6eda3fefc059a4c1ccfd73d9189c840e07",
    "unseen.json": SEAL,
}


def check_rows(path, n):
    data = old.read(path)
    env = data["environment"]
    old.verify_qwen(env, old.HERE / "fidelity.py")
    if env["prompts"] != 2*n*len(data["rows"]):
        raise ValueError("Incorrect number of GPU judgments")
    for row in data["rows"]:
        if len(row["logits"]) != 2 or any(len(logits) != n for logits in row["logits"]):
            raise ValueError("Wrong number of candidates or checks")
        for values in row["logits"]:
            for j in range(0, n, 4):
                checks(values[j:j+4])
        yield row


def aligned(row, scores):
    if scores is None or any(row[k] != scores[k] for k in ("source", "options")):
        raise ValueError("Input or candidate order mismatch")
    return scores["logits"]


def records(directory=HERE):
    for name, digest in FROZEN.items():
        if old.sha(HERE / name) != digest:
            raise ValueError(f"Frozen file changed: {name}")
    dev = check_rows(directory / "dev.json", 4)
    for group, row, costs, plain, label in old.records():
        guided = None
        if previous(row, costs, plain)[0] is None:
            guided = aligned(row, next(dev, None))
        yield group, row, costs, plain, guided, label
    if next(dev, None) is not None:
        raise ValueError("Extra development scores")

    # Reuse the published translation/likelihood verification with the new
    # input file. Only the cohort name and question sheet have changed.
    with patch.object(old, "HERE", HERE):
        fresh = list(old.fresh_rows(directory))
    for (_, row, costs, label), scores in zip(fresh, check_rows(directory / "checks.json", 8), strict=True):
        pairs = aligned(row, scores)
        plain, guided = [p[:4] for p in pairs], [p[4:] for p in pairs]
        yield "contrast", row, costs, plain, guided, label


def compare(row, costs, plain, guided):
    before = previous(row, costs, plain)[0]
    only = before if before is not None else preferred(guided)
    no_gloss = decide(row, costs, plain, plain)[0]
    choice, path = decide(row, costs, plain, guided)
    if before is not None and choice != before:
        raise ValueError("Overrode earlier choice")
    rev = decide(swapped(row), costs[::-1], plain[::-1], guided[::-1] if guided else None)
    if rev != (None if choice is None else 1-choice, path):
        raise ValueError("Swapping the options changed the decision")
    return dict(previous=before, guided_only=only, no_gloss=no_gloss, final=choice), path


def summarize(directory=HERE):
    stats = defaultdict(Counter)
    output = io.StringIO()
    table = csv.writer(output, lineterminator="\n")
    table.writerow(["set", "row", "family", "source", "option_0", "option_1", "target",
                    "previous", "guided_only", "no_gloss", "final", "path", "outcome",
                    "released_english", "matches_0", "matches_1", "glossary",
                    "plain1_0", "plain2_0", "plain1_1", "plain2_1",
                    "guided1_0", "guided2_0", "guided1_1", "guided2_1",
                    "menu_0", "menu_1", "menu_neither"])
    numbers = Counter()
    for group, row, costs, plain, guided, (family, target) in records(directory):
        choices, path = compare(row, costs, plain, guided)
        for method, i in choices.items():
            counts = stats[group, method]
            counts["neither"] += int(target is None)
            counts["invalid_release"] += int(target is None and i is not None)
            counts["answerable_releases"] += int(target is not None and i is not None)
            counts["abstain" if i is None else "correct" if i == target else "wrong"] += 1
        final = choices["final"]
        status = "abstain" if final is None else "correct" if final == target else "wrong"
        numbers[group] += 1
        table.writerow([group, numbers[group], family, row["source"], *row["options"], target,
                        *choices.values(), path, status, "" if final is None else row["options"][final],
                        *[int(matches(row["source"], o)) for o in row["options"]],
                        glossary(row["source"]) if guided else "",
                        *checks(plain[0]), *checks(plain[1]),
                        *([*checks(guided[0]), *checks(guided[1])] if guided else [""]*4),
                        *[round(x, 6) for x in balanced(row["votes"])]])
    return stats, output.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=HERE)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    stats, text = summarize(args.directory)
    for (group, method), counts in stats.items():
        print(f"{group:10} {method:13}", dict(counts))
    if args.csv:
        with args.csv.open("x", encoding="utf8", newline="") as f:
            f.write(text)
