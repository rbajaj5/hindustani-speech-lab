"""Collect the baseline and glossary checks on the sealed cohort."""
import argparse
from pathlib import Path
from unittest.mock import patch

from ..recovery import run as translation
from ..kirtan import likelihood
from ..transfer import fidelity
from .gpu import HERE, original_prompts, prompts

SEAL = "7613126025814558427e81d5c2d0feccc68a7c847ae9c2f0653970550d12a072"


def examples():
    if likelihood.sha(HERE / "unseen.json") != SEAL:
        raise ValueError("Unexpected test file")
    return [{k: r[k] for k in ("source", "options")}
            for r in likelihood.read(HERE / "unseen.json")]


def paired(source, option):
    yield from original_prompts(source, option)
    yield from prompts(source, option)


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
        with patch.object(fidelity, "examples", lambda fresh: rows), patch.object(fidelity, "prompts", paired):
            fidelity.run(args.models, args.out, True)


if __name__ == "__main__":
    main()
