"""Validate the archives and replay the frozen method and comparisons on CPU."""
import argparse
from collections import Counter, defaultdict
import csv
import io
from pathlib import Path
from unittest.mock import patch

from ..contrast import report as prior
from ..kirtan.likelihood import sha
from ..kirtan.policy import dual, margins, witnesses
from ..recovery.report import swapped
from ..recovery.selection import balanced
from ..transfer import report as transfer
from ..transfer.policy import checks, preferred
from .fresh import SEAL
from .gpu import HERE, highlight
from .meaning import compatible
from .policy import decide, previous, ranking

FROZEN = {
    "fresh.py": "8aca1e28dd4d9917f9d678c01d73f232218bf8131dc788c7c0d23f3d1159516b",
    "gpu.py": "de695b259246099b72c30c17186e74c57d7bae36b4642304284360fc51ac60c9",
    "meaning.py": "cc2122b7ab0f17fac75833ea506f8561f2b8e22e6bcf212260760ee450355a26",
    "policy.py": "a9b2e942d4945964577d63d25b8d908ec7328403aa4925f2077cbf0aeec320d5",
    "PLAN.md": "8e6ff4f4f65d9b325a6e38f3d9f852e2e4fa5709bc8563fba6d7ac6e338e336f",
    "unseen.json": SEAL,
}


def records(directory=HERE):
    for name, digest in FROZEN.items():
        if sha(HERE / name) != digest:
            raise ValueError(f"Frozen file changed: {name}")
    dev = prior.check_rows(directory / "dev.json", 4)
    for group, row, costs, plain, guided, label in prior.records():
        focused = None
        if previous(row, costs, plain, guided)[0] is None:
            focused = prior.aligned(row, next(dev, None))
        yield group, row, costs, plain, guided, focused, label
    if next(dev, None) is not None:
        raise ValueError("Extra development scores")

    # Use the published verifier on this experiment's sealed input file.
    with patch.object(transfer, "HERE", HERE):
        fresh = list(transfer.fresh_rows(directory))
    scores = prior.check_rows(directory / "checks.json", 12)
    for (_, row, costs, label), result in zip(fresh, scores, strict=True):
        pairs = prior.aligned(row, result)
        plain, guided, focused = ([p[k:k+4] for p in pairs] for k in (0, 4, 8))
        yield "scope", row, costs, plain, guided, focused, label


def without_rank(row, costs, plain, guided):
    """Ablation of just the ranking condition on the non-bound path."""
    i = dual(margins(costs))
    if (i is not None and balanced(row["votes"])[i] >= .55
            and compatible(row["source"], row["options"][i])
            and (witnesses(row, i) or i in (preferred(plain), preferred(guided)))):
        return i
    return None


def compare(row, costs, plain, guided, focused):
    before = previous(row, costs, plain, guided)[0]
    choice, path = decide(row, costs, plain, guided, focused)
    if before is not None and choice != before:
        raise ValueError("Overrode a previous release")
    rank_only = before if before is not None else ranking(focused)
    ablation = (choice if path in ("bound", "previous")
                else without_rank(row, costs, plain, guided))
    if choice is not None and ablation != choice:
        raise ValueError("Unexpected change when dropping ranking requirement")
    rev = decide(swapped(row), costs[::-1], plain[::-1], guided[::-1] if guided else None,
                 focused[::-1] if focused else None)
    if rev != (None if choice is None else 1-choice, path):
        raise ValueError("Reindexing changed the decision")
    return dict(previous=before, rank_only=rank_only, without_rank=ablation, final=choice), path


def summarize(directory=HERE):
    totals = defaultdict(Counter)
    numbers = Counter()
    output = io.StringIO()
    table = csv.writer(output, lineterminator="\n")
    table.writerow(["set", "row", "family", "source", "option_0", "option_1", "target",
                    "previous", "rank_only", "without_rank", "final", "path", "outcome",
                    "released_english", "fits_0", "fits_1", "span_0", "span_1",
                    "focused1_0", "focused2_0", "focused1_1", "focused2_1",
                    "en_gap", "hi_gap", "mean_0", "mean_1", "mean_neither"])
    for g, row, costs, plain, guided, focus, (family, target) in records(directory):
        answers, path = compare(row, costs, plain, guided, focus)
        for name, i in answers.items():
            scores = totals[g, name]
            scores["neither"] += int(target is None)
            scores["invalid_release"] += int(target is None and i is not None)
            scores["answerable_releases"] += int(target is not None and i is not None)
            scores["abstain" if i is None else "correct" if i == target else "wrong"] += 1
        numbers[g] += 1
        final = answers["final"]
        outcome = "abstain" if final is None else "correct" if final == target else "wrong"
        a, b = row["options"]
        extra = ([highlight(a, b), highlight(b, a), *checks(focus[0]), *checks(focus[1])]
                 if focus else [""]*6)
        table.writerow([g, numbers[g], family, row["source"], a, b, target, *answers.values(),
                        path, outcome, "" if final is None else row["options"][final],
                        *[int(compatible(row["source"], o)) for o in (a, b)], *extra,
                        *[round(x, 6) for x in (*margins(costs), *balanced(row["votes"]))]])
    return totals, output.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=HERE)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    totals, text = summarize(args.directory)
    for (group, method), result in totals.items():
        print(f"{group:10} {method:14}", dict(result))
    if args.csv:
        with args.csv.open("x", encoding="utf8", newline="") as f:
            f.write(text)
