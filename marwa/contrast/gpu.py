"""Apply the published single-candidate GPU runner to the remaining abstentions."""
import argparse
from pathlib import Path
from unittest.mock import patch

from ..transfer import fidelity
from ..transfer.report import records, decide
from .hints import glossary

HERE = Path(__file__).parent
original_prompts = fidelity.prompts


def prompts(source, option):
    hint = "Glossary for the Hindi input (use the context): " + glossary(source) + "\n"
    for prompt in original_prompts(source, option):
        yield hint + prompt


def deferred():
    return [{"source": r["source"], "options": r["options"]}
            for _, r, c, l, _ in records() if decide(r, c, l)[0] is None]


def run(models, out, rows):
    # Replace only the examples and prompt function. Keep both orders of
    # each judgment and the same tokenizer, weights, batching and CUDA code.
    with patch.object(fidelity, "examples", lambda fresh: rows), patch.object(fidelity, "prompts", prompts):
        fidelity.run(models, out, False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    run(args.models, args.out, deferred())
