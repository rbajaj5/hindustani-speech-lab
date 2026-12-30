"""Small bilingual glossary. Only the Hindi source is used for GPU hints."""
from ..transfer.slots import SOURCE, TARGET, NUMBERS, tags
from ..kirtan.meaning import words

DAYS = {
    "monday": "सोमवार somvaar somvar somwaar somwar",
    "tuesday": "मंगलवार mangalvaar mangalvar mangalwaar mangalwar",
    "wednesday": "बुधवार budhvaar budhvar budhwaar budhwar",
    "thursday": "गुरुवार बृहस्पतिवार guruvaar guruvar guruwar guruwaar brihaspativaar",
    "friday": "शुक्रवार shukravaar shukravar shukrawar shukrawaar",
    "saturday": "शनिवार shanivaar shanivar shaniwaar shaniwar",
    "sunday": "रविवार इतवार ravivaar ravivar raviwaar raviwar itvaar itvar",
}
EXTRA = {
    **DAYS, "without": "बिना bina binaa", "which": "कौनसे कौनसी kaunse kaunsi",
    "instrument": "वाद्ययंत्र वाद्ययंत्रों साज़ साज vaadyayantra saaz",
    "microphone": "माइक माईक mic maik mike",
    "or": "या ya yaa", "noon": "दोपहर dopahar dopher", "home": "घर ghar",
}
HI = dict(SOURCE)
EN = dict(TARGET)
for key, forms in EXTRA.items():
    HI.update(dict.fromkeys(words(forms), key))
    EN[key] = key
for day in DAYS:
    EN[day + "s"] = day
EN.update(instruments="instrument", microphones="microphone", mic="microphone",
          afternoon="noon", afternoons="noon")
# Do not treat every occurrence of 'ek' as a count in the reciprocal ek doosre.
PHRASES = (
    ("की जगह", "instead_of"), ("कि जगह", "instead_of"), ("ki jagah", "instead_of"),
    ("के बजाय", "instead_of"), ("ke bajay", "instead_of"), ("ke bajaay", "instead_of"),
    ("instead of", "instead_of"), ("rather than", "instead_of"),
    ("कौन से", "which"), ("कौन सी", "which"), ("kaun se", "which"), ("kaun si", "which"),
    ("एक दूसरे", "reciprocal"), ("ek doosre", "reciprocal"), ("ek dusre", "reciprocal"),
    ("each other", "reciprocal"), ("one another", "reciprocal"),
)
GLOSS = set(EXTRA) | NUMBERS | {"morning", "evening", "night", "hour", "minute", "week",
                              "only", "before", "after", "raagi", "shabad", "gurdwara",
                              "harmonium", "tabla", "sitar", "flute", "sangat", "kirtan"}


def normalized(text, hindi):
    mapping = HI if hindi else EN
    text = " " + " ".join(words(text)) + " "
    for phrase, marker in PHRASES:
        text = text.replace(" " + phrase + " ", " " + marker.replace("_", "") + " ")
    return tags(text, mapping)


def glossary(source):
    entries = []
    for w in words(source):
        if HI.get(w) in GLOSS:
            entries.append(f"{w} = {HI[w]}")
    units = normalized(source, True)
    if "insteadof" in units:
        entries.append("X ki jagah Y = Y instead of X (Y replaces X)")
    if "which" in units:
        entries.append("kaun se / kaun si = which")
    if "reciprocal" in units:
        entries.append("ek doosre = each other")
    return ", ".join(dict.fromkeys(entries)) or "No glossary entries."
