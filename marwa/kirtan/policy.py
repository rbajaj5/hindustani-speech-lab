"""Apply one rule across all cohorts. Predictions take no labels or example indices."""
import math

from replay import select
from ..recovery.selection import balanced, predict
from .meaning import compatible, words


def margins(costs):
    """Positive favors A, negative favors B, in nats per response token."""
    a, b = costs

    def mean(record):
        n, s = record["tokens"], record["sum"]
        if type(n) is not int or n <= 0 or not math.isfinite(s) or s < 0:
            raise ValueError("Invalid token loss")
        return s / n

    return tuple(mean(b[key]) - mean(a[key]) for key in ("en", "hi"))


def dual(gaps):
    x, y = gaps
    if max(abs(x), abs(y)) >= .25 and x*y > 0:
        return int(x < 0)
    return None


def supported(i, probs):
    return (i is not None and probs[i] >= .40
            and probs[i] - max(probs[1-i], probs[2]) >= .05)


def witnesses(row, i):
    total = 0
    for key in ("base", "retry", "free"):
        r = row[key]
        if r["translation"].strip() and select(r["scores"], r["eos"]) == i:
            total += 1
    return total


def decide(row, costs):
    old, _ = predict(**row)
    if old is not None:
        return old, "previous"
    matches = [i for i, opt in enumerate(row["options"]) if compatible(row["source"], opt)]
    if len(matches) != 1:
        return None, "defer"
    i = matches[0]
    probs = balanced(row["votes"])
    if dual(margins(costs)) == i and supported(i, probs):
        return i, "bidirectional"
    # A teacher and a pupil can switch roles in both translation directions.
    # For explicitly marked who/whom questions require two blind translations.
    interrogatives = {"किसने", "किसे", "किसको", "kisne", "kise", "kisko"}
    if (row["source"].endswith("?") and interrogatives.intersection(words(row["source"]))
            and witnesses(row, i) >= 2):
        return i, "question"
    return None, "defer"
