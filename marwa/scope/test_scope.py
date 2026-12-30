"""CPU replay and controls for the frozen comparison."""
from collections import Counter
import csv
import io
import unittest

from ..kirtan.likelihood import read
from .gpu import highlight
from .meaning import compatible
from .policy import decide, ranking
from .report import HERE, SEAL, records, summarize


class Scope(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = list(records())
        cls.stats, cls.text = summarize()
        cls.rows = list(csv.DictReader(io.StringIO(cls.text)))

    def test_seal_and_balance(self):
        test = read(HERE / "unseen.json")
        self.assertIn(SEAL, (HERE / "PLAN.md").read_text(encoding="utf8"))
        self.assertEqual(len(self.cases), 244)
        self.assertEqual(len({r["source"] for _, r, *_ in self.cases}), 244)
        self.assertEqual(Counter(r["target"] for r in test), {0: 12, 1: 12, None: 8})
        self.assertEqual(sorted(Counter(r["family"] for r in test).values()), [4]*8)
        self.assertEqual(len({r["family"] for r in test if r["target"] is None}), 8)
        self.assertEqual(sum(any("\u0900" <= c <= "\u097f" for c in r["source"]) for r in test), 16)
        earlier = {label[0] for group, *_, label in self.cases if group != "scope"}
        self.assertTrue(earlier.isdisjoint({r["family"] for r in test}))
        self.assertEqual(sum(h is not None for *_, h, label in self.cases), 69+32)
        for g, r, *_, h, label in self.cases:
            self.assertTrue({"family", "target", "set"}.isdisjoint(r))
            if g == "scope":
                self.assertIsNotNone(h)

    def test_archive_and_retention(self):
        self.assertEqual((HERE / "decisions.csv").read_bytes(), self.text.encode("utf8"))
        for r in self.rows:
            if r["previous"]:
                self.assertEqual(r["previous"], r["final"])
            self.assertEqual(r["released_english"], r["option_"+r["final"]] if r["final"] else "")

    def test_all_ten_and_controls(self):
        rows = [r for r in self.rows if r["set"] == "contrast" and not r["previous"]]
        self.assertEqual(Counter(r["path"] for r in rows), {"bound": 3, "rank": 7, "defer": 8})
        self.assertEqual([int(r["row"]) for r in rows if r["path"] == "bound"], [5, 7, 8])
        for r in rows:
            self.assertEqual(r["target"], r["final"])
        self.assertEqual(self.stats["contrast", "rank_only"]["wrong"], 5)
        self.assertEqual(self.stats["contrast", "without_rank"], self.stats["contrast", "final"])

    def test_first_frozen_run_including_error(self):
        groups = {"heldout": (24, 24, 8, 8), "known": (42, 42, 12, 14),
                  "time": (9, 10, 4, 6), "research": (6, 7, 3, 5),
                  "kirtan": (24, 24, 8, 8), "transfer": (24, 24, 8, 8),
                  "contrast": (14, 24, 8, 8), "scope": (15, 19, 8, 12)}
        for group, (before, correct, neither, abstain) in groups.items():
            wrong = int(group == "scope")
            self.assertEqual(self.stats[group, "previous"]["correct"], before)
            self.assertEqual(self.stats[group, "final"], Counter(
                correct=correct, answerable_releases=correct, neither=neither,
                abstain=abstain, wrong=wrong, invalid_release=wrong))
        errors = [(r["set"], r["row"], r["final"]) for r in self.rows if r["outcome"] == "wrong"]
        self.assertEqual(errors, [("scope", "17", "0")])
        self.assertTrue(all(r["without_rank"] == r["final"] for r in self.rows))

    def test_bounds_and_timing(self):
        self.assertTrue(compatible("Kam se kam paanch.", "At least five."))
        self.assertTrue(compatible("अधिक से अधिक छह।", "At most six."))
        self.assertFalse(compatible("ज़्यादा से ज़्यादा चार।", "At least four."))
        self.assertFalse(compatible("Kam se kam aadha ghanta.", "At least an hour."))
        self.assertFalse(compatible("Der se shuru hua.", "It started early."))
        self.assertFalse(compatible("Gaane hi waale the.", "They finished singing."))
        controls = [r for r in self.rows if r["set"] == "contrast"]
        for i in (4, 11):
            r = controls[i-1]
            self.assertEqual(r["fits_1"], "0")
            self.assertEqual((r["target"], r["final"]), ("", ""))

    def test_boundary_and_order(self):
        self.assertEqual(highlight("At most six.", "At least six."), "At [ most ] six.")
        self.assertIn("[", highlight("They sing.", "They will sing."))
        high = [[9., 0.], [0., 9.]] * 2
        low = high[::-1]
        self.assertIsNone(ranking([high, high]))
        self.assertIsNone(ranking([high[:2]+low[:2], low[:2]+high[:2]]))
        self.assertEqual(ranking([low, high]), 1)
        for g, r, c, plain, guided, h, _ in self.cases:
            if g == "contrast" and decide(r, c, plain, guided, h)[1] == "rank":
                self.assertIsNone(decide(r, c, plain, guided, [high, high])[0])

    def test_development_rank_in_each_label_order(self):
        # Diagnostic only. The actual rule averages the two orders.
        count = 0
        for g, r, c, plain, guided, h, _ in self.cases:
            if g != "contrast":
                continue
            choice, path = decide(r, c, plain, guided, h)
            if path != "rank":
                continue
            for k, (winner, rival) in enumerate(zip(h[choice], h[1-choice], strict=True)):
                accept = k % 2
                self.assertGreater(winner[accept] - winner[1-accept], rival[accept] - rival[1-accept])
                count += 1
        self.assertEqual(count, 28)
