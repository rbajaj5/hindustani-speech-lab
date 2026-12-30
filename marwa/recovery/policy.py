"""Decision policy for two English options. Inference takes no family or label."""
import itertools
import math
import re
import unicodedata

from ..anchors import LATIN, choose, release
from ..retry import canonical, source_frame
from replay import CUT, select

# Terms only. Unknown tokens or a non-reversible conversion disable the script retry.
WORDS = {
    **LATIN, "क्या": "kya", "सिर्फ़": "sirf", "राग": "Raag", "गाती": "gaati",
    "गाता": "gaata", "बजाती": "bajaati", "बजाता": "bajaata", "है": "hai",
    "से": "se", "आपका": "aapka", "मतलब": "matlab", "।": ".",
}
REVERSE = {v.casefold(): k for k, v in WORDS.items()}
if len(REVERSE) != len(WORDS):
    raise ValueError("Ambiguous script dictionary")


def _convert(text):
    table = WORDS if re.search("[\u0900-\u097f]", text) else REVERSE
    tokens = re.findall(r"[A-Za-z]+|[\u0900-\u0963]+|.", text)
    try:
        result = "".join(t if t in " ‘’?," else table[t.casefold()] for t in tokens)
    except KeyError:
        return None
    if result.startswith("kya "):
        result = "K" + result[1:]
    return result


def alternate(source):
    if source_frame(source) is None:
        return None
    text = unicodedata.normalize("NFC", source)
    other = _convert(text)
    if other and _convert(other) == text and source_frame(other) == source_frame(text):
        return other
    return None


FREE = """Translate the Hindi text into idiomatic English. It may be in Latin or
Devanagari script. The subject is Indian music. Preserve performers, instruments,
raga names, the action, who did what to whom, tense, order, negation, quantities,
conditions, questions and the exact scope of modifiers. Translate quoted words.
Give only the English, without an explanation.
Hindi: """

JUDGE = """Which option fully translates the Hindi into English? The Hindi may be
written in Latin or Devanagari script and concerns Indian music. Check the subject,
action, object, tense, modifiers, names, word order, questions and negation.
A close but incorrect translation is wrong. Select the neither option if both
translations are wrong. Answer with a single letter A, B or C.
Hindi: {source}
{menu}
Answer:"""

ORDERS = tuple(itertools.permutations(range(3)))
NEITHER = "Neither translation is correct."


def menus(source, options):
    items = [*options, NEITHER]
    for order in ORDERS:
        menu = "\n".join(f"{letter}. {items[i]}" for letter, i in zip("ABC", order))
        yield JUDGE.format(source=source, menu=menu)


def minima(votes):
    """Forced-choice probabilities, originally in display order."""
    if len(votes) != len(ORDERS):
        raise ValueError("Missing permutation")
    result = [1.] * 3
    for order, probs in zip(ORDERS, votes):
        if (len(probs) != 3 or not all(math.isfinite(p) and 0 <= p <= 1 for p in probs)
                or not math.isclose(sum(probs), 1., abs_tol=1e-5)):
            raise ValueError("Bad vote")
        for i, p in zip(order, probs):
            result[i] = min(result[i], p)
    return result


def witness(text):
    return re.sub(r"\s+", " ", canonical(text)).strip().rstrip(".")


def general(options, free, votes):
    """Demand agreement across all display orders and a separate, blind translation."""
    confidence = minima(votes)
    scores = free["scores"]
    select(scores, free["eos"])  # validate
    if not free["eos"] or not free["translation"].strip():
        return None
    if len({witness(opt) for opt in options}) != 2:
        return None
    for i in (0, 1):
        supports = min(scores[2*i:2*i+2])
        other = min(scores[2-2*i:4-2*i])
        exact = witness(free["translation"]) == witness(options[i])
        if exact and supports >= CUT and confidence[i] >= .70:
            return i
        if supports >= .90 and other < .50 and confidence[i] >= .90:
            return i
    return None


def decide(source, options, base, retry, converted, free, votes):
    old, stage = choose(source, options, base, retry)
    if old is not None:
        return old, stage
    if source_frame(source) is not None:
        if converted and alternate(source) is not None:
            j = release(source, options, converted)
            if j is not None:
                return j, "script"
        return None, "defer"
    j = general(options, free, votes)
    return (j, "general") if j is not None else (None, "defer")
