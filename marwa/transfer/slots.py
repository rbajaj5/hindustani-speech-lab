"""Partial Hindi / English checks for quantities, focus and question words."""
from collections import Counter
from itertools import groupby

from ..kirtan.meaning import EN, HI, words

# The same value can be written twice distributively, e.g. तीन-तीन / three each.
# "Both" by itself supplies a count, as do inflected Hindi numerals.
TERMS = {
    "one": ("एक ek", "one once"),
    "two": ("दो दोनों दोनो do dono donon", "two both twice"),
    "three": ("तीन तीनों teen teenon tin tinon", "three thrice"),
    "four": ("चार चारों chaar char chaaron", "four"),
    "five": ("पांच पाँच paanch panch", "five"),
    "six": ("छह छः chhe chhah", "six"),
    "seven": ("सात saat", "seven"),
    "eight": ("आठ aath", "eight"),
    "nine": ("नौ nau", "nine"),
    "ten": ("दस das", "ten"),
    "eleven": ("ग्यारह gyaarah gyarah", "eleven"),
    "twelve": ("बारह baarah barah", "twelve"),
    "fifteen": ("पन्द्रह पंद्रह pandrah", "fifteen"),
    "twenty": ("बीस bees", "twenty"),
    "thirty": ("तीस tees", "thirty"),
    "more": ("ज़्यादा ज्यादा अधिक लंबा ज़्यादे zyada zyaada jyada adhik lamba", "more longer"),
    "less": ("कम छोटा छोटी chhota chhoti kam", "less fewer shorter"),
    "before": ("पहले pehle pahle", "before earlier"),
    "after": ("बाद baad", "after afterwards later"),
    "sunday": ("रविवार इतवार ravivaar ravivar itvaar", "sunday sundays"),
    "times": ("बार baar", "times"),
    "duration": ("देर der", "long"),
    "day": ("दिन din", "day days"),
    "place": ("जगह स्थान jagah sthaan", "place places"),
}
NUMERIC = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six",
           7: "seven", 8: "eight", 9: "nine", 10: "ten", 11: "eleven",
           12: "twelve", 15: "fifteen", 20: "twenty", 30: "thirty"}
NUMBERS = frozenset(NUMERIC.values())


def dictionary(base, lang):
    terms = dict(base)
    for key, versions in TERMS.items():
        for w in words(versions[lang]):
            terms[w] = key
    return terms


SOURCE, TARGET = dictionary(HI, 0), dictionary(EN, 1)


def tags(text, mapping):
    return [NUMERIC.get(int(w), w) if w.isdecimal() else mapping.get(w, w)
            for w in words(text)]


def counts(tokens, hindi):
    # Adjacent repetitions in Hindi express distribution. This check tests
    # magnitude only. The model still has to distinguish "each" from "in total".
    if hindi:
        tokens = [w for w, _ in groupby(tokens)]
    return Counter(w for w in tokens if w in NUMBERS or w.isdecimal())


def head(tokens, markers, skip=()):
    for i, word in enumerate(tokens):
        if word in markers:
            return next((t for t in tokens[i+1:] if t not in skip), "?")
    return None


def question(tokens, hindi):
    if hindi:
        which = head(tokens, {"किस", "कौनसे", "kis", "kaunse"})
        many = head(tokens, {"कितनी", "कितने", "कितना", "kitni", "kitne", "kitna"})
    else:
        which = head(tokens, {"which"})
        many = head(tokens, {"how"}, {"many", "much"})
    if which:
        return "which", which
    if many:
        return "quantity", many
    return None


def focus(tokens):
    return head(tokens, {"only"}, {"ही", "isi", "is", "इसी", "इस", "on", "at", "in",
                                   "the", "to", "this", "these", "that", "a", "for"})


def comparison(tokens):
    return tuple(t for t in tokens if t in {"more", "less"})


def signature(text, hindi):
    tokens = tags(text, SOURCE if hindi else TARGET)
    return question(tokens, hindi), focus(tokens), comparison(tokens)


def consistent(source, candidate):
    if source.endswith("?") != candidate.endswith("?"):
        return False
    hi, en = tags(source, SOURCE), tags(candidate, TARGET)
    if counts(hi, True) != counts(en, False):
        return False
    # Check polarity, event order and the presence of familiar units/participants.
    keys = {"negative", "before", "after", "raagi", "kirtan", "gurdwara", "tabla",
            "shabad", "sangat", "minute", "hour", "week", "sunday", "morning", "evening"}
    if set(hi) & keys != set(en) & keys:
        return False
    return signature(source, True) == signature(candidate, False)
