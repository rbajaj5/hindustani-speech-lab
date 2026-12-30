"""Frozen selector. The earlier worst-order rule is retained as a diagnostic."""
from ..anchors import choose, release
from ..retry import source_frame
from replay import CUT, select
from .policy import ORDERS, alternate, minima, witness


def balanced(votes):
    minima(votes)  # check shapes, finite values and normalization
    return [sum(v[o.index(i)] for o, v in zip(ORDERS, votes)) / len(ORDERS)
            for i in range(3)]


def evidence(record, i):
    scores = record["scores"]
    select(scores, record["eos"])
    if not record["eos"] or not record["translation"].strip():
        return False
    return min(scores[2*i:2*i+2]) >= CUT


def consensus(options, base, free, votes):
    """Require two blind translation witnesses and an order-balanced bilingual check."""
    if len({witness(opt) for opt in options}) != 2:
        return None
    prob = balanced(votes)
    for i in (0, 1):
        if prob[i] < .80:
            continue
        if not all(evidence(r, i) for r in (base, free)):
            continue
        if any(not evidence(r, 1-i) or witness(r["translation"]) == witness(options[i])
               for r in (base, free)):
            return i
    return None


def predict(source, options, base, retry, votes, free, converted=None):
    old, stage = choose(source, options, base, retry)
    if old is not None:
        return old, stage
    if source_frame(source) is not None:
        if converted and alternate(source) is not None:
            candidate = release(source, options, converted)
            if candidate is not None:
                return candidate, "script"
        return None, "defer"
    i = consensus(options, base, free, votes)
    return (i, "consensus") if i is not None else (None, "defer")
