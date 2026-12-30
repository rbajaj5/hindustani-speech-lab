"""Follow-up guard. The first test remains archived with its error."""
import math

from ...kirtan.meaning import words
from ...kirtan.policy import margins, witnesses
from ...recovery.selection import balanced
from ...transfer.policy import preferred
from ..meaning import LIMITS
from ..policy import decide as first

SIZE = (
    (set(words("बड़ा बड़े बड़ी बड़ा बड़ी bada badi bade bara bari bare विशाल vishal")),
     set(words("छोटा छोटे छोटी chhota chhote chhoti chota chote choti"))),
    ({"large", "big", "huge"}, {"small", "little", "tiny"}),
)


def size(text, lang):
    tokens = set(words(text))
    return {j for j, terms in enumerate(SIZE[lang]) if tokens & terms}


def repeated_bound(text, lang):
    tokens = " " + " ".join(words(text)) + " "
    return sum(tokens.count(form) for forms in LIMITS[lang].values() for form in forms) > 1


def decide(row, costs, plain, guided, focused):
    i, path = first(row, costs, plain, guided, focused)
    if i is None or path == "previous":
        return i, path
    hi, en = row["source"], row["options"][i]
    if size(hi, 0) != size(en, 1):
        return None, "size"
    if repeated_bound(hi, 0) or repeated_bound(en, 1):
        return None, "repeated_bound"
    if path == "bound" or witnesses(row, i):
        return i, path
    # If none of the blind generations uniquely supports the candidate,
    # require a strong margin in both directions or broad menu agreement.
    if min(x if i == 0 else -x for x in margins(costs)) >= math.log(2):
        return i, "strong_margins"
    if balanced(row["votes"])[i] >= .90 and preferred(plain) == preferred(guided) == i:
        return i, "strong_menu"
    return None, "weak_support"
