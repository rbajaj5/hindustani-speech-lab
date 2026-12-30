"""Reproduce the frozen study from saved GPU evidence without CUDA."""
from collections import Counter
import csv
import io
import unittest

from .baseline import SEAL
from .likelihood import HERE, read
from .policy import decide, dual, margins, supported
from .report import GROUPS, records, summarize


class Kirtan(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = list(records())
        cls.stats, cls.csv = summarize()
        cls.rows = list(csv.DictReader(io.StringIO(cls.csv)))

    def test_fresh_set(self):
        data = read(HERE / "unseen.json")
        self.assertIn(SEAL, (HERE / "PLAN.md").read_text(encoding="utf8"))
        self.assertEqual(len(self.records), 148)
        self.assertEqual(len({r["source"] for _, r, _, _ in self.records}), 148)
        self.assertEqual(Counter(r["target"] for r in data), {0: 12, 1: 12, None: 8})
        self.assertEqual(sorted(Counter(r["family"] for r in data).values()), [4]*8)
        self.assertEqual(sum(any("\u0900" <= c <= "\u097f" for c in r["source"]) for r in data), 16)
        for _, row, _, _ in self.records:
            self.assertTrue({"target", "family", "set"}.isdisjoint(row))

    def test_archive_and_totals(self):
        self.assertEqual((HERE / "decisions.csv").read_bytes(), self.csv.encode("utf8"))
        expected = [(5, 24, 8, 8), (36, 42, 14, 12), (5, 9, 7, 4),
                    (5, 5, 7, 3), (6, 10, 22, 8)]
        for group, (prior, correct, abstain, neither) in zip(GROUPS, expected, strict=True):
            self.assertEqual(self.stats[group, "previous"]["correct"], prior)
            self.assertEqual(self.stats[group, "final"], Counter(
                correct=correct, abstain=abstain, neither=neither, wrong=0, invalid_release=0))
        for r in self.rows:
            if r["previous"]:
                self.assertEqual(r["previous"], r["final"])
            if not r["target"]:
                self.assertFalse(r["final"])
            if r["final"]:
                self.assertEqual(r["target"], r["final"])

    def test_all_27_classified(self):
        old = [r for r in self.rows if r["set"] == "heldout" and not r["previous"]]
        self.assertEqual(len(old), 27)
        self.assertEqual(Counter(r["path"] for r in old),
                         {"bidirectional": 18, "question": 1, "defer": 8})
        self.assertTrue(all(r["target"] == r["final"] for r in old))
        self.assertEqual(self.stats["heldout", "dual_only"]["wrong"], 6)

    def test_role_reversal_needs_two_translations(self):
        _, row, costs, (_, target) = self.records[4]
        self.assertEqual(dual(margins(costs)), 1-target)
        self.assertEqual(decide(row, costs), (target, "question"))
        for key in ("base", "retry"):
            bad = dict(row, **{key: dict(row[key], eos=False)})
            self.assertEqual(decide(bad, costs), (None, "defer"))

    def test_fresh_rejections_and_recoveries(self):
        fresh = [r for r in self.rows if r["set"] == "kirtan"]
        self.assertEqual([r["row"] for r in fresh if r["path"] == "bidirectional"],
                         ["6", "13", "16", "30"])
        # Asking how many gurdwaras is different from counting performers.
        self.assertEqual(fresh[25]["markers_only"], "0")
        # Neither fifteen minutes less nor five more means fifteen more.
        self.assertEqual(fresh[31]["dual_menu"], "1")
        for i in (25, 31):
            self.assertEqual((fresh[i]["target"], fresh[i]["final"]), ("", ""))

    def test_ties_weak_scores_and_invalid_costs(self):
        for gaps in [(0, 1), (.24, .24), (-.7, .01)]:
            self.assertIsNone(dual(gaps))
        self.assertFalse(supported(0, [.49, .02, .49]))
        self.assertFalse(supported(1, [.30, .38, .32]))
        _, row, costs, _ = self.records[0]
        for invalid in ({"tokens": 0, "sum": 0}, {"tokens": 1, "sum": float("nan")}):
            with self.assertRaises(ValueError):
                margins([dict(costs[0], en=invalid), costs[1]])
        self.assertEqual(decide(row, [costs[0], costs[0]]), (None, "defer"))
