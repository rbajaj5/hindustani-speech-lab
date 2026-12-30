"""Apply the two published GPU runners to the sealed test without changing them."""
import argparse
from pathlib import Path
from unittest.mock import patch

from ..recovery import run as translation
from ..kirtan import likelihood
from .fidelity import HERE, examples, sha
from . import fidelity

SEAL = "8cc246768067ea06ba7424815a312fdd9bfe6f79a2c63a1b494802b74941ffb1"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("step", choices=("translations", "likelihood", "fidelity"))
    parser.add_argument("--models", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if sha(HERE / "unseen.json") != SEAL:
        raise ValueError("Unexpected test file")
    if args.step == "translations":
        with patch.object(translation, "inputs", lambda unseen: examples(True)):
            translation.run(args.models, True, args.out)
    elif args.step == "likelihood":
        with patch.object(likelihood, "inputs", lambda fresh: examples(True)):
            likelihood.run(args.models, args.out, True)
    else:
        fidelity.run(args.models, args.out, True)


if __name__ == "__main__":
    main()
