"""Verify archived evidence and reproduce the table of releases on a CPU."""
import argparse
from collections import Counter, defaultdict
import csv
import io
from pathlib import Path

from ..recovery.report import load, swapped
from ..recovery.selection import balanced, predict
from .baseline import SEAL
from .likelihood import HERE, OLD, inputs, pairs, read, sha
from .meaning import compatible
from .policy import decide, dual, margins, supported, witnesses

DEVELOPMENT = ("heldout", "known", "time", "research")
GROUPS = (*DEVELOPMENT, "kirtan")
METHODS = ("previous", "markers_only", "dual_only", "dual_menu", "final")
FROZEN = {
    HERE / "policy.py": "57a2e0ee795df2dc82ddd45efcbd7a87eaac4858d73795b6e4cc1f1481a25687",
    HERE / "meaning.py": "d48335c993a591e79bf5cc59f60f129db1856bd8c793c245f8e9f0a293e87f7f",
    OLD / "selection.py": "28069d6a8335b20a967a25191f5b793f751050aa794e82d8446c3701550aaa7a",
}


def fresh_rows(directory):
    data = read(directory / "fresh_baseline.json")
    env = data["environment"]
    reference = read(OLD.parent / "environment.json")
    if sha(HERE / "unseen.json") != SEAL or env["cohort"] != "kirtan":
        raise ValueError("Unexpected test set")
    if env["weights"] != reference["weights"] or env["models"] != reference["models"]:
        raise ValueError("Unexpected baseline models")
    for path, digest in env["files"].items():
        if sha(HERE.parents[1] / path) != digest:
            raise ValueError(f"Baseline changed: {path}")
    rows = data["rows"]
    if env["fresh_generations"] != 3*len(rows) or env["menus"] != 6*len(rows):
        raise ValueError("Unexpected baseline run size")
    for row, test in zip(rows, read(HERE / "unseen.json"), strict=True):
        if any(row[k] != test[k] for k in ("source", "options")):
            raise ValueError("Test input mismatch")
        yield "kirtan", row, (test["family"], test["target"])


def records(directory=HERE):
    for file, digest in FROZEN.items():
        if sha(file) != digest:
            raise ValueError(f"Frozen policy changed: {file.name}")
    reference = read(OLD.parent / "environment.json")
    prior = ((group, r, label) for group in DEVELOPMENT for r, label in load(OLD, group))
    for fresh, labeled in [(False, prior), (True, fresh_rows(directory))]:
        data = read(directory / ("fresh.json" if fresh else "dev.json"))
        env = data["environment"]
        if env["script"] != sha(HERE / "likelihood.py"):
            raise ValueError("Translation scoring code changed")
        weights = {k: v for k, v in reference["weights"].items() if k.startswith("model-")}
        pin = reference["models"]["Qwen3-4B-Instruct-2507"]
        if not weights or env["weights"] != weights or env["model"] != pin:
            raise ValueError("Unexpected translation model")
        jobs = {}
        for (group, row, label), result, prompt in zip(labeled, data["rows"], inputs(fresh), strict=True):
            if any(row[k] != v or result[k] != v for k, v in prompt.items()):
                raise ValueError("Scored inputs differ")
            for opt, item in zip(row["options"], result["costs"], strict=True):
                for name, question, answer in pairs(row["source"], opt):
                    if jobs.setdefault((question, answer), item[name]) != item[name]:
                        raise ValueError("Inconsistent cached score")
            yield group, row, result["costs"], label
        if len(jobs) != env["scored"]:
            raise ValueError("Unexpected run size")


def compare(row, costs):
    before, _ = predict(**row)
    chosen, path = decide(row, costs)
    expected = None if chosen is None else 1-chosen
    if decide(swapped(row), costs[::-1]) != (expected, path):
        raise ValueError("Swapping the options changed the decision")
    if before is not None and chosen != before:
        raise ValueError("Prior choice changed")
    matches = [i for i, opt in enumerate(row["options"]) if compatible(row["source"], opt)]
    by_markers = matches[0] if len(matches) == 1 else None
    by_loss = dual(margins(costs))
    by_menu = by_loss if supported(by_loss, balanced(row["votes"])) else None
    # Each diagnostic replaces only the new recovery step.
    predictions = (before, by_markers, by_loss, by_menu, chosen)
    return {method: before if before is not None else value
            for method, value in zip(METHODS, predictions, strict=True)}, path


def summarize(directory=HERE):
    results = defaultdict(Counter)
    out = io.StringIO()
    table = csv.writer(out, lineterminator="\n")
    table.writerow(["set", "row", "family", "source", "option_0", "option_1", "target",
                    *METHODS, "path", "outcome", "released_english", "en_gap", "hi_gap",
                    "mean_0", "mean_1", "mean_neither", "witnesses_0", "witnesses_1"])
    numbers = Counter()
    for group, row, costs, (family, target) in records(directory):
        choices, path = compare(row, costs)
        for method, i in choices.items():
            status = "abstain" if i is None else "correct" if i == target else "wrong"
            counts = results[group, method]
            counts[status] += 1
            counts["neither"] += int(target is None)
            counts["invalid_release"] += int(target is None and i is not None)
        numbers[group] += 1
        final = choices["final"]
        outcome = "abstain" if final is None else "correct" if final == target else "wrong"
        table.writerow([group, numbers[group], family, row["source"], *row["options"], target,
                        *choices.values(), path, outcome, "" if final is None else row["options"][final],
                        *[round(x, 6) for x in (*margins(costs), *balanced(row["votes"]))],
                        witnesses(row, 0), witnesses(row, 1)])
    return results, out.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=HERE)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    results, decisions = summarize(args.directory)
    for (group, method), count in results.items():
        print(f"{group:10} {method:14}", dict(count))
    if args.csv:
        with args.csv.open("x", encoding="utf8", newline="") as f:
            f.write(decisions)
