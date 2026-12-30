"""Ask about the disputed span in context. Labels and family names are never passed."""
import argparse
from pathlib import Path
from unittest.mock import patch

from ..contrast import report as old
from ..contrast.fresh import paired
from ..transfer import fidelity

HERE = Path(__file__).parent


def highlight(text, other):
    """Remove the common prefix and suffix from the span, keeping the entire sentence."""
    a, b = text.split(), other.split()
    first = last = 0
    limit = min(len(a), len(b))
    while first < limit and a[first] == b[first]:
        first += 1
    while last < limit-first and a[-1-last] == b[-1-last]:
        last += 1
    end = len(a)-last
    if first == end:
        first, end = max(0, first-1), min(len(a), end+1)
    return " ".join(a[:first] + ["[", *a[first:end], "]"] + a[end:])


def focused(source, option, rival):
    marked = highlight(option, rival)
    for question, answers in (
        ("Given the Hindi, is the bracketed wording correct in this English translation? "
         "Check the meaning within the sentence, including timing, quantity and who does what.",
         ("Correct", "Incorrect")),
        ("Would a careful bilingual reviewer accept the whole translation, including the words "
         "in brackets? Reject a changed detail anywhere, even if the highlighted part is accurate.",
         ("Yes", "No")),
    ):
        for a, b in (answers, answers[::-1]):
            yield (f"{fidelity.CONTEXT}{question}\nHindi: {source}\nEnglish: {marked}\n"
                   f"A. {a}\nB. {b}\nAnswer with the letter only.")


def deferred():
    return [dict(source=r["source"], options=r["options"])
            for _, r, c, plain, guided, _ in old.records()
            if old.decide(r, c, plain, guided)[0] is None]


def run(models, out, rows, fresh):
    rivals = {}
    for r in rows:
        a, b = r["options"]
        for text, other in ((a, b), (b, a)):
            if text == other or rivals.setdefault((r["source"], text), other) != other:
                raise ValueError("Ambiguous candidate pair")

    def prompts(source, option):
        if fresh:
            yield from paired(source, option)
        yield from focused(source, option, rivals[source, option])

    # Reuse the pinned Qwen weights and the same two-letter CUDA scoring code.
    with patch.object(fidelity, "examples", lambda _: rows), patch.object(fidelity, "prompts", prompts):
        fidelity.run(models, out, fresh)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    run(args.models, args.out, deferred(), False)
