"""Recover a deferred choice using a glossary computed from the source alone."""
from ..recovery.selection import balanced
from ..transfer.policy import decide as previous, preferred, checks
from .alignment import matches


def decide(row, costs, plain, guided):
    old, _ = previous(row, costs, plain)
    if old is not None:
        return old, "previous"
    i = preferred(guided)
    if i is None or min(checks(guided[1-i])) >= 0:
        return None, "defer"
    p = balanced(row["votes"])
    if p[i] <= p[2] or min(checks(plain[i])) < 2:
        return None, "defer"
    fit = [matches(row["source"], o) for o in row["options"]]
    if not fit[i]:
        return None, "defer"
    if not fit[1-i]:
        return i, "alignment"
    # No distinguishing feature. Demand strong agreement that the rival fails.
    if (p[i] >= .80 and preferred(plain) == i and
            max(*checks(plain[1-i]), *checks(guided[1-i])) < 0):
        return i, "agreement"
    return None, "defer"
