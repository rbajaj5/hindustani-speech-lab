"""Collect GPU evidence on the sealed set using the lab's pinned runners."""
import argparse
from pathlib import Path
from unittest.mock import patch

from ..recovery import run as translation
from ..kirtan import likelihood
from .gpu import HERE, run

SEAL = "299b2c8c47f799062c09cbe604f60488ddeb218b1010a6e123ad16cdf91841e9"


def examples():
    if likelihood.sha(HERE / "unseen.json") != SEAL:
        raise ValueError("Unexpected test file")
    return [{k: r[k] for k in ("source", "options")}
            for r in likelihood.read(HERE / "unseen.json")]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("translations", "likelihood", "checks"))
    parser.add_argument("--models", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    rows = examples()
    if args.step == "translations":
        with patch.object(translation, "inputs", lambda unseen: rows):
            translation.run(args.models, True, args.out)
    elif args.step == "likelihood":
        with patch.object(likelihood, "inputs", lambda fresh: rows):
            likelihood.run(args.models, args.out, True)
    else:
        run(args.models, args.out, rows, True)


if __name__ == "__main__":
    main()
