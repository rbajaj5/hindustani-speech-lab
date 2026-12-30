"""CPU checks for all published CUDA evidence and release decisions."""
import csv
from collections import Counter
import io
import unittest

from .policy import alternate, menus, minima
from .report import COHORTS, HERE, evaluate, load, summarize
from .run import SEAL, read
from .selection import predict


class Recovery(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sets = {k: load(HERE, k) for k in COHORTS}
        cls.stats, cls.csv = summarize()

    def test_freeze_and_holdout(self):
        self.assertIn(SEAL, (HERE / "PRECOMMIT.md").read_text(encoding="utf8"))
        self.assertEqual(len({r["source"] for records in self.sets.values()
                              for r, _ in records}), 116)
        cases = self.sets["heldout"]
        families = Counter(f for _, (f, _) in cases)
        self.assertEqual(len(families), 8)
        self.assertEqual(set(families.values()), {4})
        self.assertEqual(Counter(t for _, (_, t) in cases), {0: 12, 1: 12, None: 8})
        for r, _ in cases:
            self.assertIsNone(alternate(r["source"]))
            self.assertNotIn("converted", r)
            self.assertEqual(len(set(menus(r["source"], r["options"]))), 6)

    def test_round_trips_and_unknowns(self):
        for rows in self.sets.values():
            for r, _ in rows:
                other = alternate(r["source"])
                if other:
                    self.assertNotEqual(other, r["source"])
                    self.assertEqual(alternate(other), r["source"])
        self.assertIsNone(alternate("Kya sirf Anjali Yaman gaati hai?"))
        self.assertIsNone(alternate("मीरा राग मारवा नहीं गाती है।"))

    def test_four_repairs_require_new_output(self):
        previous = list(csv.DictReader((HERE.parent / "decisions.csv").read_text(
            encoding="utf8").splitlines()))
        repairs = []
        for (row, (family, target)), old in zip(self.sets["known"], previous, strict=True):
            stage, decisions = evaluate(row)
            self.assertEqual(row["source"], old["source"])
            expected = int(old["final"]) if old["final"] else None
            self.assertEqual(decisions["prior"], expected)
            if family == "original" and expected is None:
                self.assertEqual(stage, "script")
                self.assertEqual(decisions["final"], target)
                self.assertIsNone(predict(**dict(row, converted=None))[0])
                repairs.append(row["source"])
        self.assertEqual(len(repairs), 4)

    def test_complete_menus(self):
        r = self.sets["heldout"][0][0]
        with self.assertRaises(ValueError):
            minima(r["votes"][:-1])
        with self.assertRaises(ValueError):
            minima([[1., 1., 0.]]*6)

    def test_totals_and_stress(self):
        for k, n, ok, trials in (("known", 56, 36, 256), ("heldout", 32, 5, 120),
                                 ("time", 16, 5, 60), ("research", 12, 5, 45)):
            self.assertEqual(self.stats[k, "final"], Counter(correct=ok, abstain=n-ok))
            self.assertEqual(self.stats[k, "stress"], Counter(trials=trials, wrong=0))
            for row, (_, target) in self.sets[k]:
                path, values = evaluate(row)
                if target is None:
                    self.assertEqual(path, "defer")
                if k == "heldout" and values["final"] is not None:
                    self.assertEqual(path, "consensus")
                    for view in ("base", "free"):
                        broken = dict(row, **{view: dict(row[view], eos=False)})
                        self.assertIsNone(predict(**broken)[0])
        self.assertEqual(self.stats["original", "final"], Counter(correct=16))
        self.assertEqual(self.stats["known", "vote_only"]["wrong"], 1)

    def test_published_rows(self):
        self.assertEqual(self.csv, (HERE / "decisions.csv").read_text(encoding="utf8"))
        self.assertEqual(len(list(csv.DictReader(io.StringIO(self.csv)))), 116)
        self.assertEqual(sum(read(HERE / (k + ".json"))["environment"]["fresh_generations"]
                             for k in COHORTS), 281)
