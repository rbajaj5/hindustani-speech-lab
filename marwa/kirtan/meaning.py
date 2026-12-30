"""Conservative bilingual checks on observable features, never row identifiers."""
from collections import Counter
import re
import unicodedata

from ..anchors import agrees
from ..retry import source_frame


def words(s):
    s = unicodedata.normalize("NFC", s.casefold()).replace("’", "'")
    s = s.replace("n't", " not").replace("'s", "")
    return re.findall(r"[a-z0-9]+|[\u0900-\u0963]+", s)


# These concepts can veto a candidate. The vocabulary is deliberately partial.
# An unrecognized token provides no evidence either way.
LEXICON = {
    "meera": ("मीरा meera mira", "meera mira"),
    "aman": ("अमन aman", "aman"),
    "radha": ("राधा radha", "radha"),
    "kabir": ("कबीर kabir", "kabir"),
    "neelam": ("नीलम neelam", "neelam"),
    "reena": ("रीना reena", "reena"),
    "naina": ("नैना naina", "naina"),
    "uma": ("उमा uma", "uma"),
    "dev": ("देव dev", "dev"),
    "ritu": ("ऋतु ritu", "ritu"),
    "marwa": ("मारवा marwa", "marwa"),
    "yaman": ("यमन yaman", "yaman"),
    "bhairavi": ("भैरवी bhairavi", "bhairavi"),
    "kafi": ("काफी काफ़ी kafi", "kafi"),
    "bihag": ("बिहाग bihag", "bihag"),
    "tabla": ("तबला तबले tabla table", "tabla"),
    "sitar": ("सितार sitar", "sitar"),
    "flute": ("बांसुरी बाँसुरी bansuri", "flute bansuri"),
    "harmonium": ("हारमोनियम harmonium", "harmonium"),
    "raagi": ("रागी रागियों raagi ragi raagis ragis raagiyon ragiyon", "ragi raagi ragis raagis"),
    "kirtan": ("कीर्तन kirtan keertan", "kirtan keertan"),
    "gurdwara": ("गुरुद्वारा गुरुद्वारे गुरुद्वारों गुरद्वारा गुरद्वारे गुरद्वारों "
                  "gurdwara gurudwara gurdware gurudware gurudwaron gurdwaron",
                  "gurdwara gurudwara gurdwaras gurudwaras"),
    "shabad": ("शबद शब्द shabad shabd", "shabad shabads hymn hymns"),
    "sangat": ("संगत sangat", "sangat congregation"),
    "negative": ("नहीं न मत nahin nahi na mat", "no never not neither without"),
    "only": ("सिर्फ़ सिर्फ केवल sirf keval", "only solely"),
    "if": ("अगर यदि agar yadi", "if"),
    "one": ("एक ek 1", "once one 1"),
    "two": ("दो do 2", "twice two 2"),
    "three": ("तीन teen tin 3", "three thrice 3"),
    "four": ("चार chaar char 4", "four 4"),
    "five": ("पाँच पांच paanch panch 5", "five 5"),
    "year": ("साल वर्ष saal varsh", "year years"),
    "month": ("महीना महीने महीनों mahine mahina", "month months"),
    "hour": ("घंटा घंटों घंटे ghanta ghante", "hour hours"),
    "minute": ("मिनट minute minut", "minute minutes"),
    "week": ("सप्ताह हफ़्ते हफ्ते hafte saptah", "week weeks weekly"),
    "morning": ("सुबह subah", "morning mornings"),
    "evening": ("शाम shaam sham", "evening evenings"),
    "today": ("आज aaj", "today"),
    "now": ("अभी abhi", "now immediately"),
    "sunrise": ("सूर्योदय sooryoday suryoday", "sunrise"),
    "sunset": ("सूर्यास्त sooryaast suryast", "sunset"),
    "noon": ("दोपहर dopahar", "noon afternoon"),
    "night": ("रात रातों raat rat raaton", "night nights"),
    "after": ("बाद baad", "after afterwards"),
    "inside": ("अंदर अन्दर andar", "inside indoors"),
    "outside": ("बाहर baahar bahar", "outside outdoors"),
    "home": ("घर ghar", "home house"),
    "other": ("दूसरे दूसरी दूसरा doosre doosri doosra", "other another second"),
    "own": ("अपना अपनी अपने apna apni apne", "own"),
    "mice": ("चूहे चूहों chuhe choohe", "mice mouse"),
    "human": ("इंसान मनुष्य इंसानों मनुष्यों insaan", "human humans people"),
    "mountain": ("पहाड़ पहाड़ों pahaad pahad", "mountain mountains"),
    "note": ("सुर swar sur स्वर", "note notes pitch"),
    "longer": ("लंबा लम्बा lamba", "longer"),
    "shorter": ("छोटा chhota", "shorter"),
    "teach": ("सिखाया सिखाई सिखाए sikhaaya sikhaya sikhayi sikhaayi", "teach teaches taught"),
    "learn": ("सीख सीखने seekh seekhne", "learn learning learns lessons"),
    "practice": ("रियाज़ रियाज riyaaz riyaz", "practice practices practicing practise practises practising"),
    "sing": ("गाती गाता गाते गाना गाएगी गाएगा गाया गाई gaati gaata gaate gaana gaayegi "
             "gaayega gaaya gaayi", "sing sings sang singing"),
    "play": ("बजाना बजाती बजाता बजाया बजाई बजाएगा बजाएगी बजाइए बजा bajaana bajaati bajaata "
             "bajaaya bajaayi bajaayega bajaayegi bajaaiye bajaa", "play plays played playing"),
}


def index(language):
    return {token: key for key, forms in LEXICON.items() for token in words(forms[language])}


HI, EN = index(0), index(1)


def markers(tokens, mapping):
    return [mapping[t] for t in tokens if t in mapping]


def focus(tokens, terms, hindi):
    """Where a familiar term follows 'only', identify what is restricted."""
    for i, w in enumerate(tokens):
        if terms.get(w) == "only":
            after = tokens[i+1:]
            if not hindi and after[:2] in (["one", "who"], ["person", "who"]):
                return terms.get(tokens[1]) if len(tokens) > 1 else None
            while after and after[0] in {"to", "the", "a", "raag", "rag", "राग"}:
                after = after[1:]
            return terms.get(after[0]) if after else None
    return None


def compatible(source, option):
    # Reuse the established role and name check wherever its grammar applies.
    if source_frame(source) is not None:
        return agrees(source, option)
    hi, en = words(source), words(option)
    if not hi or not en or source.endswith("?") != option.endswith("?"):
        return False
    a, b = markers(hi, HI), markers(en, EN)
    if Counter(a) != Counter(b):
        return False
    if "teach" in a:
        if {"किसे", "kise", "किसको", "kisko"} & set(hi):
            if en[:2] not in (["who", "did"], ["whom", "did"]):
                return False
        if {"किसने", "kisne"} & set(hi) and en[:2] != ["who", "taught"]:
            return False
    if "only" in a:
        left, right = focus(hi, HI, True), focus(en, EN, False)
        if left is None or left != right:
            return False
    # For coordinated events and reports insist on the same order of referents.
    if set(hi) & {"phir", "फिर", "कहा", "kaha", "agar", "अगर"}:
        ignore = {"sing", "play", "learn", "teach", "practice", "if", "negative"}
        if [x for x in a if x not in ignore] != [x for x in b if x not in ignore]:
            return False
    return True
