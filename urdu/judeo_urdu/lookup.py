"""Search the Judeo-Urdu text records. Only search keys are normalized."""
import argparse
import json
from pathlib import Path
import unicodedata as ud


MANIFEST = Path(__file__).with_name("manifest.json")


def key(text, *, unpointed=False):
    """Tokenize on whitespace. Keep Hebrew points unless explicitly folded."""
    text = ud.normalize("NFD", text.casefold())
    if unpointed:
        text = "".join(ch for ch in text
                       if not ("\u0591" <= ch <= "\u05c7" and ud.category(ch) == "Mn"))
    return ud.normalize("NFC", text).split()


def lookup(query, items, *, unpointed=False):
    """Yield each matching record once, including all its source spellings."""
    words = key(query, unpointed=unpointed)
    if not words:
        raise ValueError("Enter at least one search word.")
    n = len(words)
    for item in items:
        fields = [form["text"] for form in item["forms"]]
        fields.extend([item["reading"], *item["search_aliases"]])
        for field in fields:
            tokens = key(field, unpointed=unpointed)
            if any(tokens[i:i+n] == words for i in range(len(tokens) - n + 1)):
                yield item
                break


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", nargs="*", help="A word or phrase. Omit to list all records.")
    parser.add_argument("--unpointed", action="store_true",
                        help="Ignore Hebrew combining marks during lookup.")
    args = parser.parse_args()
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if args.query:
        try:
            data["items"] = list(lookup(" ".join(args.query), data["items"],
                                        unpointed=args.unpointed))
        except ValueError as exc:
            parser.error(str(exc))
    print(json.dumps(data, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
