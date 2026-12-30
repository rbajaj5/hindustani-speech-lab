"""Conservative agreement tests for two candidate translations."""
from ..anchors import agrees
from ..kirtan.meaning import compatible
from ..retry import source_frame
from ..transfer.slots import counts, focus, question, comparison
from .hints import DAYS, NUMBERS, normalized

# Partial lists. Unknown terms cannot establish semantic equivalence.
MUSIC = {"raagi", "kirtan", "gurdwara", "tabla", "shabad", "sangat", "harmonium", "sitar",
         "flute", "instrument", "microphone", "marwa", "yaman", "bhairavi"}
WHEN = set(DAYS) | {"morning", "evening", "noon", "night", "hour", "minute", "week"}
TRACK = MUSIC | WHEN | {"negative", "only", "before", "after", "home", "or",
                        "without", "reciprocal", "which", "insteadof"}
CHANGE = WHEN | NUMBERS | {"tabla", "sitar", "flute", "harmonium", "marwa", "yaman", "bhairavi"}


def replacement(tokens, hindi):
    """Extract (superseded, actual) when both arguments are recognized."""
    if tokens.count("insteadof") != 1:
        return None
    k = tokens.index("insteadof")
    left = next((w for w in reversed(tokens[:k]) if w in CHANGE), None)
    right = next((w for w in tokens[k+1:] if w in CHANGE), None)
    if not left or not right or left == right:
        return None
    return (left, right) if hindi else (right, left)


def matches(source, option):
    if source_frame(source) is not None:
        return agrees(source, option)
    if source.endswith("?") != option.endswith("?"):
        return False
    hi, en = normalized(source, True), normalized(option, False)
    if "teach" in hi and not compatible(source, option):
        return False
    if counts(hi, True) != counts(en, False) or set(hi) & TRACK != set(en) & TRACK:
        return False
    if "insteadof" in hi:
        pair = replacement(hi, True)
        if pair is None or pair != replacement(en, False):
            return False
    if "which" in hi:
        if question(hi, False) != question(en, False):
            return False
    elif question(hi, True) != question(en, False):
        return False
    return focus(hi) == focus(en) and comparison(hi) == comparison(en)
