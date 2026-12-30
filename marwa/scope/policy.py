"""Supplement prior releases only on deferred pairs with corroboration."""
from ..contrast.policy import decide as previous
from ..kirtan.policy import dual, margins, witnesses
from ..recovery.selection import balanced
from ..transfer.policy import checks, preferred
from .meaning import compatible, parse


def ranking(focused):
    # These prompts often score BOTH sentences negatively. Use only the
    # relative evidence and require at least one nat in each comparison.
    x, y = (checks(logits) for logits in focused)
    gaps = [a-b for a, b in zip(x, y, strict=True)]
    if min(gaps) >= 1:
        return 0
    if max(gaps) <= -1:
        return 1
    return None


def decide(row, costs, plain, guided, focused):
    before, _ = previous(row, costs, plain, guided)
    if before is not None:
        return before, "previous"
    source = row["source"]
    fits = [j for j, option in enumerate(row["options"]) if compatible(source, option)]
    p = balanced(row["votes"])
    # At most and at least are indivisible constraints. Require the other
    # words and counts to match too, and both original judgments to agree.
    if len(fits) == 1 and parse(source, 0)[1]:
        i = fits[0]
        if p[i] > p[2] and preferred(guided) == preferred(plain) == i:
            return i, "bound"
    i = ranking(focused)
    if i not in fits or dual(margins(costs)) != i or p[i] < .55:
        return None, "defer"
    if witnesses(row, i) or i in (preferred(plain), preferred(guided)):
        return i, "rank"
    return None, "defer"
