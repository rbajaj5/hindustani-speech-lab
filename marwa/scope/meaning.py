"""Check whole quantity phrases and a limited set of timing and event contrasts."""
from ..contrast.alignment import matches
from ..kirtan.meaning import words

# Replace the whole phrase before the earlier word-level comparison counts
# kam ("less") or adhik ("more"). The head and the number are separate tests.
BOUNDS = {
    "minimum": ("कम से कम|कमसेकम|न्यूनतम|kam se kam|kam se kum|kamsekam|kum se kum",
                "at least|no fewer than|no less than|a minimum of"),
    "maximum": ("अधिक से अधिक|ज़्यादा से ज़्यादा|ज्यादा से ज्यादा|अधिकतम|"
                "adhik se adhik|zyada se zyada|zyaada se zyaada|jyada se jyada",
                "at most|no more than|a maximum of"),
}
FEATURES = {
    "half": ("आधा|आधे|आधी|aadha|aadhe|aadhi|adha|adhe", "half"),
    "late": ("देर से|देरी से|der se|deri se", "late|delayed|with a delay|with a short delay"),
    "early": ("जल्दी|समय से पहले|jaldi|samay se pehle", "early|ahead of time"),
    "next": ("अगला|अगली|अगले|agla|agli|agle", "next"),
    "about_to": ("ही वाले थे|ही वाली थी|ही वाला था|hi waale the|hi wale the|hi wala tha|hi wali thi",
                 "about to|on the verge of"),
    "together": ("साथ मिलकर|साथ साथ|saath milkar|saath saath|sath milkar", "together|jointly"),
    "separate": ("अलग अलग|अलग से|alag alag|alag se", "separately|individually"),
    "alone": ("अकेले|अकेला|अकेली|akele|akela|akeli", "alone|on their own|by themselves"),
    "third": ("तीसरे|तीसरा|तीसरी|teesre|teesra|teesri", "third|3rd"),
    "fourth": ("चौथे|चौथा|चौथी|chauthe|chautha|chauthi", "fourth|4th"),
}


def index(table, lang):
    return {key: [" " + " ".join(words(p)) + " " for p in pair[lang].split("|")]
            for key, pair in table.items()}


LIMITS = [index(BOUNDS, lang) for lang in (0, 1)]
CUES = [index(FEATURES, lang) for lang in (0, 1)]


def parse(text, lang):
    tokens = " " + " ".join(words(text)) + " "
    limits = []
    for kind, forms in LIMITS[lang].items():
        for form in forms:
            if form in tokens:
                limits.append(kind)
                tokens = tokens.replace(form, " ")
    features = {key for key, forms in CUES[lang].items() if any(f in tokens for f in forms)}
    if limits:
        text = tokens.strip() + ("?" if text.endswith("?") else "")
    return text, tuple(limits), features


def compatible(source, option):
    s, bound, left = parse(source, 0)
    o, other, right = parse(option, 1)
    if bound != other or left != right or len(bound) > 1:
        return False
    return matches(s, o)
