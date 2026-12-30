"""Post-test diagnostic only. This veto cannot select a new translation."""
from ...kirtan.meaning import words

BUS = {"bus", "बस"}
RAIL = {"रेल", "रेलवे", "ट्रेन", "railway", "rail", "train"}
STOPS = {"अड्डा", "अड्डे", "स्टैंड", "स्टेशन", "adda", "adde", "stop",
         "stand", "station", "terminal", "depot"}


def station_types(text):
    tokens = words(text)
    return {mode for mode, names in (("bus", BUS), ("rail", RAIL))
            if any(a in names and b in STOPS for a, b in zip(tokens, tokens[1:]))}


def veto(row, selected):
    if selected is None:
        return None
    source = station_types(row["source"])
    candidate = station_types(row["options"][selected])
    return selected if source == candidate else None
