"""Frozen fallback for deferred choices. No key, family, or dataset argument."""
from math import isfinite

from ..anchors import agrees
from ..retry import source_frame
from ..kirtan.policy import decide as previous, dual, margins, supported
from ..recovery.selection import balanced
from .slots import consistent, signature


def checks(logits):
    """Mean log odds for accept vs reject within each reversed label pair."""
    if len(logits) != 4 or any(len(p) != 2 or not all(map(isfinite, p)) for p in logits):
        raise ValueError("Expected four pairs of finite logits")
    diffs = [a-b for a, b in logits]
    return (diffs[0]-diffs[1])/2, (diffs[2]-diffs[3])/2


def preferred(logits):
    a, b = map(checks, logits)
    for i, (x, y) in enumerate(((a, b), (b, a))):
        if min(x) >= 2 and all(s > t for s, t in zip(x, y)):
            return i
    return None


def question_support(row, i, gaps):
    """Confirm what is being asked, even if other translation details are noisy."""
    q = signature(row["source"], True)[0]
    if q is None or q[1] not in {"gurdwara", "raagi", "times", "duration", "shabad"}:
        return False
    option, other = row["options"][i], row["options"][1-i]
    if signature(option, False)[0] != q or signature(other, False)[0] == q:
        return False
    if min(x if i == 0 else -x for x in gaps) < .5:
        return False
    return sum(row[k]["eos"] and signature(row[k]["translation"], False)[0] == q
               for k in ("base", "retry", "free")) >= 2


def decide(row, costs, logits):
    prior, _ = previous(row, costs)
    if prior is not None:
        return prior, "previous"
    s, opts = row["source"], row["options"]
    fits = [i for i, o in enumerate(opts) if consistent(s, o)
            and (source_frame(s) is None or agrees(s, o))]
    choice, gaps, probs = preferred(logits), margins(costs), balanced(row["votes"])
    if choice in fits and probs[choice] >= .50 and supported(choice, probs):
        # If both pass the surface checks, demand stronger menu evidence and
        # explicit rejection of the foil by both single-candidate checks.
        clear = len(fits) == 1 or (probs[choice] >= .90 and max(checks(logits[1-choice])) < 0)
        if clear and dual(gaps) == choice:
            return choice, "fidelity"
        # When focus, comparison or wh-head differs, require a unique structural match.
        sig = signature(s, True)
        if len(fits) == 1 and any(sig) and sig != signature(opts[1-choice], False):
            return choice, "contrast"
    if len(fits) == 1 and probs[2] < .10 and question_support(row, fits[0], gaps):
        return fits[0], "question"
    return None, "defer"
