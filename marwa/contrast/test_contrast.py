"""CPU checks for the sealed comparison and the full GPU archive."""
from collections import Counter
import csv
import io
import unittest

from .alignment import matches
from .hints import glossary
from .policy import decide
from .report import HERE, SEAL, old, records, summarize


class Contrast(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = list(records())
        cls.stats, cls.text = summarize()
        cls.rows = list(csv.DictReader(io.StringIO(cls.text)))

    def test_seal_and_balance(self):
        test = old.read(HERE / "unseen.json")
        self.assertIn(SEAL, (HERE / "PLAN.md").read_text(encoding="utf8"))
        self.assertEqual(len(self.cases), 212)
        self.assertEqual(len({r["source"] for _, r, *_ in self.cases}), 212)
        self.assertEqual(Counter(r["target"] for r in test), {0: 12, 1: 12, None: 8})
        self.assertEqual(sorted(Counter(r["family"] for r in test).values()), [4]*8)
        self.assertEqual(len({r["family"] for r in test if r["target"] is None}), 8)
        self.assertEqual(sum(any("\u0900" <= c <= "\u097f" for c in r["source"]) for r in test), 16)
        earlier = {label[0] for group, *_, label in self.cases if group != "contrast"}
        self.assertTrue(earlier.isdisjoint({r["family"] for r in test}))
        for g, row, _, _, guided, _ in self.cases:
            self.assertTrue({"family", "target", "set"}.isdisjoint(row))
            if g == "contrast":
                self.assertIsNotNone(guided)
        self.assertEqual(sum(a is not None for *_, a, label in self.cases), 60+32)

    def test_csv_and_retention(self):
        self.assertEqual((HERE / "decisions.csv").read_bytes(), self.text.encode("utf8"))
        for r in self.rows:
            if r["previous"]:
                self.assertEqual(r["previous"], r["final"])
            self.assertEqual(r["released_english"], r["option_"+r["final"]] if r["final"] else "")

    def test_nine_and_neither(self):
        earlier = [r for r in self.rows if r["set"] == "transfer" and not r["previous"]]
        self.assertEqual(Counter(r["path"] for r in earlier), {"alignment": 9, "defer": 8})
        self.assertEqual([r["row"] for r in earlier if r["final"] and not r["no_gloss"]], ["20", "29"])
        for r in earlier:
            self.assertEqual(r["final"], r["target"])
        self.assertEqual(sum(self.stats[g, "guided_only"]["wrong"] for g in old.GROUPS), 3)

    def test_all_results(self):
        # Previous correct, final correct, neither valid, total withheld.
        groups = {"heldout": (24, 24, 8, 8), "known": (42, 42, 12, 14),
                  "time": (9, 9, 4, 7), "research": (6, 6, 3, 6),
                  "kirtan": (24, 24, 8, 8), "transfer": (15, 24, 8, 8),
                  "contrast": (14, 14, 8, 18)}
        for group, (previous, correct, neither, abstain) in groups.items():
            self.assertEqual(self.stats[group, "previous"]["correct"], previous)
            self.assertEqual(self.stats[group, "final"], Counter(
                correct=correct, answerable_releases=correct, neither=neither,
                abstain=abstain, wrong=0, invalid_release=0))
        self.assertEqual(self.stats["transfer", "no_gloss"]["correct"], 22)

    def test_fresh_comparison(self):
        fresh = [r for r in self.rows if r["set"] == "contrast"]
        self.assertEqual(len(fresh), 32)
        for r in fresh:
            self.assertEqual(r["previous"], r["final"])
            self.assertEqual(r["no_gloss"], r["final"])
        self.assertEqual(self.stats["contrast", "guided_only"], Counter(
            correct=20, wrong=1, abstain=11, neither=8, invalid_release=1,
            answerable_releases=20))
        self.assertEqual((fresh[3]["target"], fresh[3]["guided_only"], fresh[3]["final"]),
                         ("", "1", ""))

    def test_sunday_and_substitutions(self):
        self.assertIn("ravivaar = sunday", glossary("ravivaar"))
        self.assertTrue(matches("रविवार या सोमवार?", "Sunday or Monday?"))
        self.assertFalse(matches("रविवार या सोमवार?", "Saturday or Monday?"))
        self.assertTrue(matches("Teen ki jagah do.", "Two instead of three."))
        self.assertFalse(matches("तीन की जगह दो।", "Three instead of two."))
        self.assertTrue(matches("सुबह की जगह शाम।", "Evening instead of morning."))
        self.assertFalse(matches("Bina mic ke.", "With a microphone."))

    def test_glossary_uses_source_terms(self):
        self.assertIn("chhah = six", glossary("chhah baje ya saat baje?"))
        self.assertIn("saat = seven", glossary("chhah baje ya saat baje?"))
        self.assertNotIn("eight", glossary("chhah baje ya saat baje?"))
        self.assertIn("रविवार = sunday", glossary("रविवार को"))

    def test_controls_under_injected_guided_scores(self):
        # One deliberately overconfident guided check for each invalid option.
        yes = [[9., 0.], [0., 9.]] * 2
        no = yes[::-1]
        trials = 0
        for group, r, costs, plain, _, (_, target) in self.cases:
            if group != "transfer" or target is not None:
                continue
            for guided in ([yes, no], [no, yes]):
                self.assertIsNone(decide(r, costs, plain, guided)[0])
                trials += 1
        self.assertEqual(trials, 16)
