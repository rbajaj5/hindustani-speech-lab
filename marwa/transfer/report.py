"""Verify earlier and current GPU archives, replay both methods, and export decisions."""
import argparse
from collections import Counter, defaultdict
import csv
import io
from pathlib import Path

from ..kirtan import report as prior
from ..kirtan.likelihood import pairs
from ..recovery.policy import alternate
from ..recovery.report import swapped
from ..recovery.selection import balanced
from .fidelity import HERE, PRIOR, examples, read, sha
from .fresh import SEAL
from .policy import checks, decide, margins, preferred, previous
from .slots import consistent

GROUPS = (*prior.GROUPS, "transfer")
FROZEN = {
    "policy.py": "90c6807c7278d56401edefbe97f984a44abbc2b07fe8a7dede5ca7860bae07d8",
    "slots.py": "1ed5829bb03bacc7b925b789247525bbac23042e3bf5601e68204cdf444db5d0",
    "fresh.py": "bb905f25afcef0715b9c6677f31e5b0764e499e638e4610858a3442146e44ed3",
    "fidelity.py": "15f56efe8be0a184c58f4c0d02e3222ca2ae71be4a8fb32994a7bedc0976e427",
    "PLAN.md": "68400cb9d57aec54bfc08e964b3b9888005682dc99680d60b684821efec68d21",
    "unseen.json": SEAL,
}


def verify_qwen(env, script):
    ref = read(PRIOR.parent / "environment.json")
    weights = {k: v for k, v in ref["weights"].items() if k.startswith("model-")}
    if (not weights or env["weights"] != weights or env["script"] != sha(script)
            or env["model"] != ref["models"]["Qwen3-4B-Instruct-2507"]):
        raise ValueError(f"Unexpected weights, model or script for {script.name}")


def fresh_rows(directory):
    base = read(directory / "translations.json")
    losses = read(directory / "likelihood.json")
    env = base["environment"]
    ref = read(PRIOR.parent / "environment.json")
    if env["models"] != ref["models"] or env["weights"] != ref["weights"]:
        raise ValueError("Unexpected translation models")
    for name, digest in env["files"].items():
        if sha(HERE.parents[1] / name) != digest:
            raise ValueError(f"Previous runner changed: {name}")
    verify_qwen(losses["environment"], PRIOR / "likelihood.py")
    jobs = {}
    n = 0
    for row, score, test in zip(base["rows"], losses["rows"], read(HERE / "unseen.json"), strict=True):
        if any(row[k] != test[k] or score[k] != test[k] for k in ("source", "options")):
            raise ValueError("Inputs differ")
        if ("converted" in row) != (alternate(row["source"]) is not None):
            raise ValueError("Unexpected script evidence")
        n += 3 + int("converted" in row)
        for option, item in zip(row["options"], score["costs"], strict=True):
            for name, question, answer in pairs(row["source"], option):
                if jobs.setdefault((question, answer), item[name]) != item[name]:
                    raise ValueError("Inconsistent cached score")
        yield "transfer", row, score["costs"], (test["family"], test["target"])
    if len(jobs) != losses["environment"]["scored"]:
        raise ValueError("Inconsistent likelihood run size")
    if (n, 6*len(base["rows"])) != (env["fresh_generations"], env["menus"]):
        raise ValueError("Inconsistent translation run size")


def records(directory=HERE):
    for name, digest in FROZEN.items():
        if sha(HERE / name) != digest:
            raise ValueError(f"Frozen file changed: {name}")
    for fresh, rows in ((False, prior.records()), (True, fresh_rows(directory))):
        data = read(directory / ("fidelity.json" if fresh else "dev.json"))
        verify_qwen(data["environment"], HERE / "fidelity.py")
        if len(data["rows"]) * 8 != data["environment"]["prompts"]:
            raise ValueError("Inconsistent fidelity run size")
        for (g, row, costs, label), scores, example in zip(rows, data["rows"], examples(fresh), strict=True):
            if any(row[k] != v or scores[k] != v for k, v in example.items()):
                raise ValueError("Wrong source or options")
            yield g, row, costs, scores["logits"], label


def compare(row, costs, logits):
    old = previous(row, costs)[0]
    fallback = preferred(logits) if old is None else old
    final, path = decide(row, costs, logits)
    if old is not None and final != old:
        raise ValueError("Previous release changed")
    if decide(swapped(row), costs[::-1], logits[::-1]) != (None if final is None else 1-final, path):
        raise ValueError("Reindexing changed the release")
    return {"previous": old, "fidelity_only": fallback, "final": final}, path


def summarize(directory=HERE):
    totals = defaultdict(Counter)
    out = io.StringIO()
    table = csv.writer(out, lineterminator="\n")
    table.writerow(["set", "row", "family", "source", "option_0", "option_1", "target",
                    "previous", "fidelity_only", "final", "path", "outcome", "released_english",
                    "slots_0", "slots_1", "check1_0", "check2_0", "check1_1", "check2_1",
                    "en_gap", "hi_gap", "mean_0", "mean_1", "mean_neither"])
    indices = Counter()
    for group, row, costs, logits, (family, target) in records(directory):
        outcomes, path = compare(row, costs, logits)
        for method, choice in outcomes.items():
            status = "abstain" if choice is None else "correct" if choice == target else "wrong"
            stats = totals[group, method]
            stats[status] += 1
            stats["neither"] += int(target is None)
            stats["invalid_release"] += int(target is None and choice is not None)
            stats["answerable_releases"] += int(target is not None and choice is not None)
        final = outcomes["final"]
        indices[group] += 1
        status = "abstain" if final is None else "correct" if final == target else "wrong"
        table.writerow([group, indices[group], family, row["source"], *row["options"], target,
                        *outcomes.values(), path, status, "" if final is None else row["options"][final],
                        *[int(consistent(row["source"], o)) for o in row["options"]],
                        *checks(logits[0]), *checks(logits[1]),
                        *[round(x, 6) for x in (*margins(costs), *balanced(row["votes"]))]])
    return totals, out.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=HERE)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    counts, decisions = summarize(args.directory)
    for (group, method), stats in counts.items():
        print(f"{group:10} {method:15}", dict(stats))
    if args.csv:
        with args.csv.open("x", encoding="utf8", newline="") as f:
            f.write(decisions)
