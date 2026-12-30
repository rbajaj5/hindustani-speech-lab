"""Offline replication of the transfer experiment from archived CUDA evidence."""
from collections import Counter
import csv
import io
import unittest

from .policy import checks, decide, preferred
from .report import HERE, SEAL, read, records, summarize
from .slots import consistent


class Transfer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.items = list(records())
        cls.results, cls.csv = summarize()
        cls.rows = list(csv.DictReader(io.StringIO(cls.csv)))
        cls.kirtan = [r for r in cls.rows if r["set"] == "kirtan"]

    def test_seal_and_unique_sources(self):
        self.assertIn(SEAL, (HERE / "PLAN.md").read_text(encoding="utf8"))
        test = read(HERE / "unseen.json")
        self.assertEqual(Counter(r["target"] for r in test), {0: 12, 1: 12, None: 8})
        self.assertEqual(sorted(Counter(r["family"] for r in test).values()), [4]*8)
        self.assertEqual(len({r["family"] for r in test if r["target"] is None}), 8)
        self.assertEqual(sum(any("\u0900" <= c <= "\u097f" for c in r["source"]) for r in test), 16)
        self.assertEqual(len(self.items), 180)
        self.assertEqual(len({r["source"] for _, r, *_ in self.items}), 180)
        for _, r, *_ in self.items:
            self.assertTrue({"family", "target", "set"}.isdisjoint(r))

    def test_csv_and_retention(self):
        self.assertEqual((HERE / "decisions.csv").read_bytes(), self.csv.encode("utf8"))
        for r in self.rows:
            if r["previous"]:
                self.assertEqual(r["previous"], r["final"])
            if r["final"]:
                self.assertEqual(r["released_english"], r["option_" + r["final"]])
            else:
                self.assertFalse(r["released_english"])

    def test_results_by_group(self):
        # Before, after, no valid choice, abstained (including no valid choice).
        expected = {"heldout": (24, 24, 8, 8), "known": (42, 42, 12, 14),
                    "time": (9, 9, 4, 7), "research": (5, 6, 3, 6),
                    "kirtan": (10, 24, 8, 8), "transfer": (12, 15, 8, 17)}
        for g, (before, after, neither, abstain) in expected.items():
            self.assertEqual(self.results[g, "previous"]["correct"], before)
            self.assertEqual(self.results[g, "final"], Counter(
                correct=after, answerable_releases=after, abstain=abstain,
                neither=neither, wrong=0, invalid_release=0))
        test = [r for r in self.rows if r["set"] == "transfer"]
        self.assertEqual([r["row"] for r in test if not r["previous"] and r["final"]],
                         ["6", "11", "15"])
        # The unguarded preference changes Sunday to Saturday.
        self.assertEqual(self.results["transfer", "fidelity_only"]["wrong"], 1)
        self.assertEqual((test[28]["target"], test[28]["fidelity_only"], test[28]["final"]),
                         ("1", "0", ""))

    def test_original_22_deferrals(self):
        deferred = [r for r in self.kirtan if not r["previous"]]
        self.assertEqual(len(deferred), 22)
        self.assertEqual(Counter(r["path"] for r in deferred),
                         {"fidelity": 11, "contrast": 2, "question": 1, "defer": 8})
        self.assertEqual(sum(bool(r["target"]) for r in deferred), 14)
        for row in deferred:
            self.assertEqual(row["target"], row["final"])
        self.assertEqual(self.results["kirtan", "fidelity_only"]["correct"], 23)
        self.assertEqual(self.results["kirtan", "fidelity_only"]["wrong"], 0)

    def test_question_override_requires_support(self):
        samples = [item for item in self.items if item[0] == "kirtan"]
        _, row, costs, logits, (_, target) = samples[13]
        self.assertIsNone(preferred(logits))
        self.assertTrue(all(a < b for a, b in zip(checks(logits[target]), checks(logits[1-target]))))
        self.assertEqual(decide(row, costs, logits), (target, "question"))
        incomplete = dict(row, base=dict(row["base"], eos=False), free=dict(row["free"], eos=False))
        self.assertEqual(decide(incomplete, costs, logits), (None, "defer"))
        self.assertEqual(decide(row, costs[::-1], logits), (None, "defer"))

    def test_focus_and_quantities(self):
        for n in (21, 22, 25, 27, 28, 31):
            r = self.kirtan[n-1]
            self.assertEqual([i for i in ("0", "1") if consistent(r["source"], r["option_" + i])],
                             [r["target"]])
        for n in (8, 15, 23, 26, 32):
            r = self.kirtan[n-1]
            self.assertFalse(any(consistent(r["source"], r["option_" + i]) for i in ("0", "1")))

    def test_label_order_and_malformed_evidence(self):
        bias = [[10., 1.]]*4
        self.assertEqual(checks(bias), (0., 0.))
        strong = [[9., 1.], [1., 9.]]*2
        self.assertEqual(preferred([bias, strong]), 1)
        self.assertIsNone(preferred([strong, strong]))
        for bad in ([], strong[:-1], [[float("nan"), 0.]]*4):
            with self.assertRaises(ValueError):
                checks(bad)
