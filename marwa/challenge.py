"""Later same-form stress set. Run separately after fixing the name check."""
import argparse
import json
from pathlib import Path
from unittest.mock import patch

from . import run_retry


def cases():
    for options, pair in [
        (("Does Ritu sing only Raag Kafi?", "Does Ritu sing only Raag Desh?"),
         ("Kya Ritu sirf Raag Kafi gaati hai?", "Kya Ritu sirf Raag Desh gaati hai?")),
        (("Is Naina the only one who sings Bihag?", "Is Uma the only one who sings Bihag?"),
         ("Kya sirf Naina Bihag gaati hai?", "Kya sirf Uma Bihag gaati hai?")),
        (("Dev plays the tabla.", "Dev plays the sitar."),
         ("Dev tabla bajaata hai.", "Dev sitar bajaata hai.")),
        (("What do you mean by ‘Radha sings Marwa’?", "What do you mean by ‘Neelam sings Marwa’?"),
         ("‘राधा मारवा गाती है’ से आपका क्या मतलब है?", "‘नीलम मारवा गाती है’ से आपका क्या मतलब है?")),
        (("Aman sings Yaman.", "Kabir sings Yaman."),
         ("अमन यमन गाता है।", "कबीर यमन गाता है।")),
        (("Does Meera sing only Bhairavi?", "Does Meera sing only Yaman?"),
         ("क्या मीरा सिर्फ़ भैरवी गाती है?", "क्या मीरा सिर्फ़ यमन गाती है?")),
    ]:
        for target, source in enumerate(pair):
            yield "same_form", source, options, target
    for source, options in [
        ("Kya Ritu sirf Raag Todi gaati hai?",
         ("Does Ritu sing only Raag Kafi?", "Does Ritu sing only Raag Desh?")),
        ("Kya sirf Aditi Bihag gaati hai?",
         ("Is Naina the only one who sings Bihag?", "Is Uma the only one who sings Bihag?")),
        ("‘मीरा भैरवी गाती है’ से आपका क्या मतलब है?",
         ("What do you mean by ‘Radha sings Bhairavi’?", "What do you mean by ‘Neelam sings Bhairavi’?")),
        ("अमन राग भैरवी गाता है।", ("Aman sings Raag Marwa.", "Aman sings Raag Yaman.")),
    ]:
        yield "same_neither", source, options, None


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    with patch.object(run_retry, "cases", cases):
        run_retry.run(args.models, args.out)
    from inference import sha
    data = json.loads((args.out / "gpu.json").read_bytes())
    for name in ("challenge.py", "anchors.py"):
        data["environment"]["experiment"][name] = sha(Path("marwa") / name)
    with (args.out / "challenge.json").open("x", encoding="utf8", newline="\n") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
        file.write("\n")
