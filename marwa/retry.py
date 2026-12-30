"""Selective release for two-option Hindi music prompts. No answer key at inference."""
import re
import unicodedata

from replay import CUT, select


def source_frame(text):
    """Only the music constructions tested here. Unknown constructions defer."""
    words = unicodedata.normalize("NFC", text.casefold()).split()
    if not words or set(words) & {
        "bhi", "भी", "nahi", "nahin", "नहीं", "na", "न", "mat", "मत",
    }:
        return None
    question = text.endswith("?")
    if text.startswith("‘") and text.endswith(("’ se aapka kya matlab hai?",
                                              "’ से आपका क्या मतलब है?")):
        if text.count("’") != 1:
            return None
        kind = "quote"
        words = text[1:text.index("’")].casefold().split()
    elif question and words[0] in {"kya", "क्या"}:
        only = [i for i, w in enumerate(words) if w in {"sirf", "सिर्फ़", "सिर्फ"}]
        if only not in ([1], [2]):
            return None
        kind = "person" if only == [1] else "object"
        words.pop(only[0])
        words = words[1:]
    elif text.endswith(("।", ".")):
        kind = "statement"
    else:
        return None
    if len(words) < 4 or words[-1].rstrip("।.?") not in {"hai", "है"}:
        return None
    action = {"gaati": "sing", "गाती": "sing", "gaata": "sing", "गाता": "sing",
              "bajaata": "play", "बजाता": "play", "bajaati": "play", "बजाती": "play"}
    verb = action.get(words[-2])
    # Single-word names and objects, or the two-word object Raag + name.
    if not verb or len(words) != (5 if words[1] in {"raag", "राग"} else 4):
        return None
    return kind, verb


def canonical(english):
    """For option comparison only. Never change the raw model record."""
    s = unicodedata.normalize("NFC", english).casefold()
    s = re.sub("[‘’“”'\"]", "", s)
    s = " ".join(s.split())
    s = re.sub(r"\bmiraa?\b", "meera", s)
    s = re.sub(r"\brag\b", "raag", s)
    # The prepared options test focus, not habitual vs progressive aspect.
    s = re.sub(r"^is (\w+) singing only ", r"does \1 sing only ", s)
    return re.sub(r"^(\w+) is singing in ", r"\1 sings ", s)


def compatible(frame, sentence):
    if frame is None:
        return False
    kind, verb = frame
    s = canonical(sentence)
    patterns = {
        "person": rf"is \w+ the only (?:one|person) who {verb}s .+\?",
        "object": rf"does \w+ {verb} only .+\?",
        "statement": rf"\w+ {verb}s .+\.",
        "quote": rf"what do you mean by \w+ {verb}s .+\?",
    }
    return bool(re.fullmatch(patterns[kind], s))


def guard(source, options, record):
    """A unique matching option must still clear the original two-way NLI floor."""
    scores = record["scores"]
    select(scores, record["eos"])  # validate the four probabilities as in the lab
    frame = source_frame(source)
    text = record["translation"]
    if not record["eos"] or not compatible(frame, text):
        return None
    matches = [i for i, option in enumerate(options) if canonical(text) == canonical(option)]
    if len(matches) != 1:
        return None
    i = matches[0]
    return i if min(scores[2*i:2*i+2]) >= CUT else None


def decide(source, options, first, retry):
    """Return the index of an English option, never the generated string."""
    choice = guard(source, options, first)
    if choice is not None:
        return choice, "first"
    choice = guard(source, options, retry)
    return (choice, "retry") if choice is not None else (None, "defer")


def mark(sentence):
    parts = sentence.split()
    for i, word in enumerate(parts):
        if word in {"sirf", "सिर्फ़", "सिर्फ"} and i + 1 < len(parts):
            last = i + 2 if parts[i+1].casefold() in {"raag", "राग"} else i + 1
            if last < len(parts):
                parts[i+1] = "[" + parts[i+1]
                parts[last] += "]"
            break
    return " ".join(parts) + " =>"


RETRY = """Translate the following Hindi into English, in the simple present. In Indian classical music gaati hai / गाती है = sings. Keep the spelling of names, including Raag if written. When [brackets] appear, that is the exact phrase restricted by only. If the performer is in brackets, begin "Is" and use "the only one who". If the music is in brackets, begin "Does" and put "only" before the music. Translate a quotation into normal English word order, preserving the question addressed to "you". Give just the English without brackets.

Kya sirf [Lila] chai banaati hai? => Is Lila the only one who makes tea?
क्या लीला सिर्फ़ [चाय] बनाती है? => Does Lila make only tea?
‘दीपा दूध पीती है’ से आपका क्या मतलब है? => What do you mean by ‘Deepa drinks milk’?
Tara kavita padhti hai. => Tara reads poetry.
Kya Tara sirf [kavita] padhti hai? => Does Tara read only poetry?
क्या सिर्फ़ [तारा] कविता पढ़ती है? => Is Tara the only one who reads poetry?
‘Nita kaala namak kharidti hai’ se aapka kya matlab hai? => What do you mean by ‘Nita buys black salt’?

"""
