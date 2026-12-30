"""Second check after the first round of injected errors. No fitting or GPU scores here."""
from .retry import canonical, compatible, guard, source_frame


# Explicit transliterations for the limited Devanagari vocabulary. Roman names
# pass through. A missing transliteration withholds the case.
LATIN = {
    "मीरा": "Meera", "राधा": "Radha", "कबीर": "Kabir", "नीलम": "Neelam", "अमन": "Aman",
    "मारवा": "Marwa", "यमन": "Yaman", "भैरवी": "Bhairavi", "तबला": "tabla", "सितार": "sitar",
}


def agrees(source, option):
    """Compare the subject and the object in their respective positions."""
    frame = source_frame(source)
    if not compatible(frame, option):
        return False
    kind, verb = frame
    words = source.casefold().split("’")[0].lstrip("‘").split()
    if kind in ("person", "object"):
        words = words[1:]
        words.pop(0 if kind == "person" else 1)
    person, music = words[0], words[-3]
    person, music = (LATIN.get(w, w).casefold() for w in (person, music))
    if not all(w.isascii() and w.isalpha() for w in (person, music)):
        return False
    prefix = "raag " if words[1] in {"राग", "raag"} else ""
    english = canonical(option).rstrip(".?").split()
    pos = {"person": 1, "object": 1, "statement": 0, "quote": 5}[kind]
    if english[pos] != person:
        return False
    start = {"person": 7, "object": 4, "statement": 2, "quote": 7}[kind]
    obj = " ".join(english[start:])
    if verb == "play":
        obj = obj.removeprefix("the ")
    return obj == prefix + music


def release(source, options, record):
    i = guard(source, options, record)
    return i if i is not None and agrees(source, options[i]) else None


def choose(source, options, base, retry):
    for stage, result in (("first", base), ("retry", retry)):
        i = release(source, options, result)
        if i is not None:
            return i, stage
    return None, "defer"
