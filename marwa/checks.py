"""Authored transfer and rejection cases. The original controls live in study.py."""
from .study import controls


def cases():
    for track, topic, options, pair in controls():
        for target, text in enumerate(pair):
            yield "original", text, options, target

    # Same constructions, changed people, ragas and instruments. Never in the prompt.
    pairs = [
        (("क्या नीलम सिर्फ़ राग यमन गाती है?", "क्या सिर्फ़ नीलम राग यमन गाती है?"),
         ("Does Neelam sing only Raag Yaman?", "Is Neelam the only one who sings Raag Yaman?")),
        (("Kya Radha sirf Bhairavi gaati hai?", "Kya sirf Radha Bhairavi gaati hai?"),
         ("Does Radha sing only Bhairavi?", "Is Radha the only one who sings Bhairavi?")),
        (("Kya Kabir sirf tabla bajaata hai?", "Kya sirf Kabir tabla bajaata hai?"),
         ("Does Kabir play only the tabla?", "Is Kabir the only one who plays the tabla?")),
        (("क्या अमन सिर्फ़ सितार बजाता है?", "क्या सिर्फ़ अमन सितार बजाता है?"),
         ("Does Aman play only the sitar?", "Is Aman the only one who plays the sitar?")),
        (("राधा राग भैरवी गाती है।", "‘राधा राग भैरवी गाती है’ से आपका क्या मतलब है?"),
         ("Radha sings Raag Bhairavi.", "What do you mean by ‘Radha sings Raag Bhairavi’?")),
        (("Neelam Yaman gaati hai.", "‘Neelam Yaman gaati hai’ se aapka kya matlab hai?"),
         ("Neelam sings Yaman.", "What do you mean by ‘Neelam sings Yaman’?")),
        (("Aman sitar bajaata hai.", "‘Aman sitar bajaata hai’ se aapka kya matlab hai?"),
         ("Aman plays the sitar.", "What do you mean by ‘Aman plays the sitar’?")),
        (("कबीर तबला बजाता है।", "‘कबीर तबला बजाता है’ से आपका क्या मतलब है?"),
         ("Kabir plays the tabla.", "What do you mean by ‘Kabir plays the tabla’?")),
    ]
    for pair, options in pairs:
        for target, text in enumerate(pair):
            yield "transfer", text, options, target

    # Both options invalid. Include in-frame changes as well as unsupported forms.
    focus = ("Does Meera sing only Raag Marwa?", "Is Meera the only one who sings Raag Marwa?")
    quote = ("Meera sings Raag Marwa.", "What do you mean by ‘Meera sings Raag Marwa’?")
    for text, options in [
        ("क्या मीरा भी राग मारवा गाती है?", focus),
        ("Kya Meera Raag Marwa gaati hai?", focus),
        ("Kya Meera sirf Raag Yaman gaati hai?", focus),
        ("क्या सिर्फ़ राधा राग मारवा गाती है?", focus),
        ("मीरा राग मारवा नहीं गाती है।", quote),
        ("Meera Raag Marwa bajaati hai.", quote),
        ("‘Meera Raag Yaman gaati hai’ se aapka kya matlab hai?", quote),
        ("नीलम राग मारवा गाती है।", quote),
    ]:
        yield "neither", text, options, None
