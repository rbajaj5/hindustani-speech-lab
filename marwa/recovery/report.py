"""Replay the frozen policy, check provenance and export auditable choices."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import io
from pathlib import Path

from replay import select

from ..anchors import choose
from ..retry import source_frame
from .policy import ORDERS, alternate, decide
from .run import HERE, SEAL, inputs, read
from .selection import balanced, predict
from . import research_cases, time_cases


SUPPLEMENTS = {"time": time_cases, "research": research_cases}
COHORTS = ("known", "heldout", *SUPPLEMENTS)


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(directory, group):
    data = read(directory / (group + ".json"))
    env = data["environment"]
    reference = read(HERE.parent / "environment.json")
    if env["weights"] != reference["weights"] or env["models"] != reference["models"]:
        raise ValueError("Model provenance mismatch")
    for name, digest in env["files"].items():
        if sha(HERE.parents[1] / name) != digest:
            raise ValueError(f"Evidence provenance mismatch for {name}")
    if group in SUPPLEMENTS:
        authored = list(SUPPLEMENTS[group].cases())
        labels = [(family, target) for family, _, _, target in authored]
        expected_inputs = [dict(source=text, options=list(opts)) for _, text, opts, _ in authored]
    elif group == "heldout":
        if sha(HERE / "unseen.json") != SEAL:
            raise ValueError("Unexpected unseen set")
        labels = [(r["family"], r["target"]) for r in read(HERE / "unseen.json")]
        expected_inputs = inputs(True)
    else:
        labels = [(r["set"], r["target"]) for p in ("gpu.json", "challenge.json")
                  for r in read(HERE.parent / p)["rows"]]
        expected_inputs = inputs(False)
    n = 0
    for row, expected in zip(data["rows"], expected_inputs, strict=True):
        if any(row[k] != v for k, v in expected.items()):
            raise ValueError("Input or original output mismatch")
        other = alternate(row["source"])
        if ("converted" in row) != (other is not None):
            raise ValueError("Script conversion mismatch")
        if group == "heldout" and source_frame(row["source"]) is not None:
            raise ValueError("Holdout overlaps the prior grammar")
        n += (1 if group == "known" else 3) + int(other is not None)
        for key in ("base", "free", "retry", "converted"):
            if key in row:
                select(row[key]["scores"], row[key]["eos"])
                if type(row[key]["eos"]) is not bool:
                    raise ValueError("Invalid termination flag")
    if n != env["fresh_generations"] or len(labels)*6 != env["menus"]:
        raise ValueError("Run totals disagree")
    return list(zip(data["rows"], labels, strict=True))


def swapped(row):
    """Re-index the six real menus, keeping the reject option at index two."""
    rev = dict(row, options=row["options"][::-1])
    rename = (1, 0, 2)
    rev["votes"] = [row["votes"][ORDERS.index(tuple(rename[i] for i in order))]
                    for order in ORDERS]
    for k in ("base", "free", "retry", "converted"):
        if k in row:
            scores = row[k]["scores"]
            rev[k] = dict(row[k], scores=scores[2:] + scores[:2])
    return rev


def evaluate(r):
    prior, _ = choose(r["source"], r["options"], r["base"], r["retry"])
    selected, path = predict(**r)
    strict, _ = decide(r["source"], r["options"], r["base"], r["retry"],
                       r.get("converted"), r["free"], r["votes"])
    means = balanced(r["votes"])
    vote = next((i for i in (0, 1) if means[i] >= .8), None)
    if prior is not None and prior != selected:
        raise ValueError("Previous release changed")
    if predict(**swapped(r)) != (None if selected is None else 1-selected, path):
        raise ValueError("Option order failure")
    return path, {"prior": prior, "vote_only": vote, "worst_order_policy": strict,
                  "final": selected}


def stress(row, wrong):
    """Substitute one invalid English option into one generation channel at a time."""
    scores = [0., 0., 0., 0.]
    scores[2*wrong:2*wrong+2] = [1., 1.]
    injected = dict(translation=row["options"][wrong], scores=scores, eos=True)
    for key in ("base", "retry", "free", "converted"):
        if key in row:
            yield predict(**dict(row, **{key: injected}))[0] == wrong


def summarize(directory=HERE):
    out = io.StringIO()
    table = csv.writer(out, lineterminator="\n")
    table.writerow(["set", "family", "source", "option_0", "option_1", "target", "prior",
                    "path", "choice", "outcome", "released_english", "other_script",
                    "translation_of_other_script", "free_translation",
                    "mean_0", "mean_1", "mean_neither"])
    totals = defaultdict(Counter)
    for group in COHORTS:
        for r, (family, target) in load(directory, group):
            path, values = evaluate(r)
            for method, choice in values.items():
                status = "abstain" if choice is None else "correct" if choice == target else "wrong"
                totals[group, method][status] += 1
                if method == "final":
                    totals[family, method][status] += 1
            i = values["final"]
            result = "abstain" if i is None else "correct" if i == target else "wrong"
            table.writerow([group, family, r["source"], *r["options"], target,
                            values["prior"], path, i, result, "" if i is None else r["options"][i],
                            alternate(r["source"]), r.get("converted", {}).get("translation", ""),
                            r["free"]["translation"], *[round(x, 6) for x in balanced(r["votes"])]])
            for j in (0, 1):
                if j != target:
                    errors = list(stress(r, j))
                    totals[group, "stress"].update(trials=len(errors), wrong=sum(errors))
    return totals, out.getvalue()


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--directory", type=Path, default=HERE)
    p.add_argument("--csv", type=Path, help="New path to write row decisions")
    args = p.parse_args()
    totals, csv_text = summarize(args.directory)
    for (group, method), result in totals.items():
        print(f"{group:24} {method:20}", dict(result))
    if args.csv:
        with args.csv.open("x", encoding="utf8", newline="") as f:
            f.write(csv_text)
