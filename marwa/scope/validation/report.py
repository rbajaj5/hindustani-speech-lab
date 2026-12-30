"""Replay both fixed policies. Retain the original error and separate the new test."""
import argparse
from collections import Counter, defaultdict
import csv
import io
from pathlib import Path
from unittest.mock import patch

from ...contrast import report as archive
from ...kirtan.likelihood import read, sha
from ...recovery.report import swapped
from ...transfer import report as transfer
from .. import report as original
from .fresh import HERE, SEAL
from .policy import decide
from .station import veto

FROZEN = {
    "policy.py": "6de1cb7941a177f980303005c9cafe54683f72f8ea3372f467bd6103fc840411",
    "unseen.json": SEAL,
    "fresh.py": "e69d0853652d5cc1c6a1edc4697f50269d7eb36e4ff72cde46105f1ad8363047",
    "PLAN.md": "9a41701881b49d758000d7b578a8b8f8244d41df257fb0d3327ce317c717ccf5",
}


def records(directory=HERE):
    for name, digest in FROZEN.items():
        if sha(HERE / name) != digest:
            raise ValueError(f"Changed file: {name}")
    yield from original.records()

    # Redirect just the input sheet. The verifier still locates upstream
    # code and weights relative to the original repository root.
    def read_sheet(path):
        return read(HERE / "unseen.json" if path == transfer.HERE / "unseen.json" else path)

    with patch.object(transfer, "read", read_sheet):
        fresh = list(transfer.fresh_rows(directory))
    scores = archive.check_rows(directory / "checks.json", 12)
    for (_, row, costs, label), result in zip(fresh, scores, strict=True):
        pairs = archive.aligned(row, result)
        plain, guided, focused = ([p[k:k+4] for p in pairs] for k in (0, 4, 8))
        yield "validation", row, costs, plain, guided, focused, label


def summarize(directory=HERE):
    stats = defaultdict(Counter)
    numbers = Counter()
    output = io.StringIO()
    table = csv.writer(output, lineterminator="\n")
    table.writerow(["set", "row", "family", "source", "option_0", "option_1", "target",
                    "previous", "first", "revised", "path", "outcome", "released_english",
                    "posthoc_station_veto"])
    for g, row, cost, plain, guided, focus, (family, target) in records(directory):
        base, _ = original.compare(row, cost, plain, guided, focus)
        revised, path = decide(row, cost, plain, guided, focus)
        if base["previous"] is not None and revised != base["previous"]:
            raise ValueError("Prior release changed")
        if revised is not None and revised != base["final"]:
            raise ValueError("Unexpected new release")
        rev = decide(swapped(row), cost[::-1], plain[::-1], guided[::-1] if guided else None,
                     focus[::-1] if focus else None)
        if rev != (None if revised is None else 1-revised, path):
            raise ValueError("Reindexing changed decision")
        predictions = dict(previous=base["previous"], first=base["final"], revised=revised)
        posthoc = veto(row, revised)
        for key, j in dict(predictions, posthoc=posthoc).items():
            counts = stats[g, key]
            counts["neither"] += int(target is None)
            counts["invalid_release"] += int(target is None and j is not None)
            counts["answerable_releases"] += int(target is not None and j is not None)
            counts["abstain" if j is None else "correct" if j == target else "wrong"] += 1
        numbers[g] += 1
        status = "abstain" if revised is None else "correct" if revised == target else "wrong"
        table.writerow([g, numbers[g], family, row["source"], *row["options"], target,
                        *predictions.values(), path, status,
                        "" if revised is None else row["options"][revised], posthoc])
    return stats, output.getvalue()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=HERE)
    parser.add_argument("--csv", type=Path)
    args = parser.parse_args()
    totals, table = summarize(args.directory)
    for (group, method), result in totals.items():
        print(f"{group:12} {method:10}", dict(result))
    if args.csv:
        with args.csv.open("x", encoding="utf8", newline="") as f:
            f.write(table)
