"""Offline scoring of GPU translations and two-option releases."""
import argparse
import csv
import io
import json
from pathlib import Path

from replay import CUT, select

from .anchors import agrees, choose, release
from .challenge import cases as later_cases
from .checks import cases
from .pilots import PILOTS
from .retry import canonical, compatible, decide, guard, source_frame

HERE = Path(__file__).parent


def decisions(row):
    """Never use the answer index to decide. Score all ablations on the same rows."""
    source, options, first, retry = (row[k] for k in ("source", "options", "base", "retry"))
    choices = {k: select(row[k]["scores"], row[k]["eos"])
               for k in ("base", *PILOTS, "retry") if k in row}
    # Diagnostics only. How much of the two-option task can syntax alone solve?
    frame = source_frame(source)
    same_form = [i for i, opt in enumerate(options) if compatible(frame, opt)]
    choices["form_only"] = same_form[0] if len(same_form) == 1 else None
    # Conversely, can agreement with the generated English replace the source check?
    matches = [i for i, opt in enumerate(options)
               if canonical(opt) == canonical(retry["translation"])]
    choices["match_only"] = None
    if retry["eos"] and len(matches) == 1:
        i = matches[0]
        if min(retry["scores"][2*i:2*i+2]) >= CUT:
            choices["match_only"] = i
    names = [i for i, opt in enumerate(options) if agrees(source, opt)]
    choices["source_only"] = names[0] if len(names) == 1 else None
    choices["guard_only"] = release(source, options, first)
    choices["before_names"], _ = decide(source, options, first, retry)
    choices["final"], path = choose(source, options, first, retry)
    return path, choices


def reverse(row):
    swapped = {"source": row["source"], "options": row["options"][::-1]}
    for k in ("base", *PILOTS, "retry"):
        if k in row:
            scores = row[k]["scores"]
            swapped[k] = dict(row[k], scores=scores[2:] + scores[:2])
    return swapped


def outcome(choice, target):
    if choice is None:
        return "abstain"
    return "correct" if choice == target else "wrong"


def decision_csv(rows):
    buffer = io.StringIO()
    table = csv.writer(buffer, lineterminator="\n")
    table.writerow(["set", "source", "option_0", "option_1", "target", "baseline",
                    "path", "final", "outcome", "released_english"])
    for r in rows:
        path, values = decisions(r)
        choice = values["final"]
        table.writerow([r["set"], r["source"], *r["options"], r["target"], values["base"],
                        path, choice, outcome(choice, r["target"]),
                        "" if choice is None else r["options"][choice]])
    return buffer.getvalue()


def stress(row, j):
    """Give a known-wrong English option perfect synthetic NLI support."""
    scores = [0., 0., 0., 0.]
    scores[2*j:2*j+2] = [1., 1.]
    fake = dict(translation=row["options"][j], scores=scores, eos=True)
    return [rule(row["source"], row["options"], fake) is not None
            for rule in (guard, release)]


def summarize(rows):
    totals, changes = {}, {}
    for row in rows:
        path, values = decisions(row)
        revpath, rev = decisions(reverse(row))
        if path != revpath or any(rev[k] != (None if v is None else 1-v)
                                  for k, v in values.items()):
            raise ValueError("Choice depends on option order")
        group, target = row["set"], row["target"]
        for k, choice in values.items():
            counts = totals.setdefault(group, {}).setdefault(
                k, dict(correct=0, wrong=0, abstain=0))
            counts[outcome(choice, target)] += 1
        if group == "original":
            key = (outcome(values["base"], target), path, outcome(values["final"], target))
            changes[key] = changes.get(key, 0) + 1

    injected = [stress(r, j) for r in rows for j in range(2) if j != r["target"]]
    return dict(totals=totals,
                original_transitions=[[*k, v] for k, v in changes.items()],
                order_checks=len(rows), injected=len(injected),
                injected_before_names=sum(a for a, b in injected),
                injected_releases=sum(b for a, b in injected))


def verify(data, challenge=None):
    original = json.loads((HERE / "controls.json").read_bytes())["text"]
    env = json.loads((HERE / "environment.json").read_bytes())
    rows, expected = list(data["rows"]), list(cases())
    if challenge is not None:
        rows.extend(challenge["rows"])
        expected.extend(later_cases())
    for run in (data, challenge):
        if run is not None:
            for k in ("models", "weights"):
                if run["environment"][k] != env[k]:
                    raise ValueError(f"Different {k} from the baseline")
    for row, (group, src, options, target) in zip(rows, expected, strict=True):
        if (row["set"], row["source"], tuple(row["options"]), row["target"]) != (
                group, src, options, target):
            raise ValueError("Case mismatch")
        for key in ("base", "retry", *(PILOTS if group == "original" else ())):
            pred = row[key]
            if type(pred["eos"]) is not bool or not pred["translation"].strip():
                raise ValueError("Malformed output")
            select(pred["scores"], pred["eos"])
    rerun = [r for r in rows if r["set"] == "original"]
    for row, saved in zip(rerun, original, strict=True):
        if any(row["base"][k] != saved[k] for k in ("translation", "eos", "scores")):
            raise ValueError("GPU baseline differs from controls.json")
    return summarize(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", nargs="?", type=Path, default=HERE / "gpu.json")
    parser.add_argument("--challenge", type=Path, default=HERE / "challenge.json")
    parser.add_argument("--rows", action="store_true", help="Show all retry outputs and decisions")
    parser.add_argument("--json", action="store_true", help="Print full counts in JSON")
    parser.add_argument("--csv", type=Path, help="New file for the per-case decisions")
    args = parser.parse_args()
    data = json.loads(args.run.read_bytes())
    challenge = json.loads(args.challenge.read_bytes())
    summary = verify(data, challenge)
    if args.csv:
        with args.csv.open("x", encoding="utf8", newline="") as output:
            output.write(decision_csv(data["rows"] + challenge["rows"]))
    if args.rows:
        for i, row in enumerate(data["rows"] + challenge["rows"]):
            path, values = decisions(row)
            print(i, row["set"], row["source"], "|", row["retry"]["translation"], "|",
                  path, values["final"], outcome(values["final"], row["target"]))
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        for group, methods in summary["totals"].items():
            print(f"{group:16} correct  wrong  abstain")
            for method, counts in methods.items():
                print(f"{method:16} {counts['correct']:7} {counts['wrong']:6} {counts['abstain']:8}")
        print("Order checks:", summary["order_checks"])
        print("Injected errors released before/after the name check:",
              summary["injected_before_names"], "->", summary["injected_releases"],
              "out of", summary["injected"])
