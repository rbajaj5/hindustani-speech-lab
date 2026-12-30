"""Replay the initial and follow-up results side by side."""
from collections import Counter
import csv
import io
import unittest

from .policy import repeated_bound, size
from .station import veto
from .report import HERE, SEAL, original, read, records, summarize


class Validation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = list(records())
        cls.stats, cls.text = summarize()
        cls.rows = list(csv.DictReader(io.StringIO(cls.text)))

    def test_independent_sheet(self):
        test = read(HERE / "unseen.json")
        self.assertIn(SEAL, (HERE / "PLAN.md").read_text(encoding="utf8"))
        self.assertEqual(len(self.cases), 276)
        self.assertEqual(len({r["source"] for _, r, *_ in self.cases}), 276)
        self.assertEqual(Counter(r["target"] for r in test), {0: 12, 1: 12, None: 8})
        self.assertEqual(sorted(Counter(r["family"] for r in test).values()), [4]*8)
        self.assertEqual(len({r["family"] for r in test if r["target"] is None}), 8)
        self.assertEqual(sum(any("\u0900" <= c <= "\u097f" for c in r["source"]) for r in test), 16)
        older = {label[0] for g, *_, label in self.cases if g != "validation"}
        self.assertTrue(older.isdisjoint({r["family"] for r in test}))
        for _, row, *_ in self.cases:
            self.assertTrue({"family", "target", "set"}.isdisjoint(row))

    def test_original_preserved(self):
        self.assertEqual((HERE / "decisions.csv").read_bytes(), self.text.encode("utf8"))
        with (original.HERE / "decisions.csv").open(encoding="utf8") as f:
            earlier = list(csv.DictReader(f))
        for old, new in zip(earlier, self.rows[:244], strict=True):
            for k in ("source", "target", "previous", "row", "set"):
                self.assertEqual(old[k], new[k])
            self.assertEqual(old["final"], new["first"])
            if old["outcome"] == "correct":
                self.assertEqual(old["final"], new["revised"])
        for r in self.rows:
            if r["previous"]:
                self.assertEqual(r["previous"], r["revised"])

    def test_hall_case_and_retained_recoveries(self):
        changes = [(r["set"], r["row"], r["first"], r["revised"], r["path"])
                   for r in self.rows[:244] if r["first"] != r["revised"]]
        self.assertEqual(changes, [("scope", "17", "0", "", "size")])
        self.assertEqual(self.stats["contrast", "revised"]["correct"], 24)
        self.assertEqual(self.stats["contrast", "revised"]["abstain"], 8)
        self.assertEqual(self.stats["scope", "revised"]["correct"], 19)
        self.assertEqual(self.stats["scope", "revised"]["abstain"], 13)
        self.assertEqual(self.stats["scope", "first"]["invalid_release"], 1)
        self.assertEqual(self.stats["scope", "revised"]["wrong"], 0)

    def test_modifier_checks(self):
        self.assertEqual(size("बड़ा हॉल", 0), size("large hall", 1))
        self.assertNotEqual(size("बड़ा हॉल", 0), size("small hall", 1))
        self.assertTrue(repeated_bound("kam se kam paanch aur kam se kam teen", 0))
        self.assertFalse(repeated_bound("at least six", 1))

    def test_report_tables(self):
        md = (original.HERE / "README.md").read_text(encoding="utf8")
        for group, start in (("scope", "| First test construction"), ("validation", "| Construction |")):
            rows = [r for r in self.rows if r["set"] == group]
            families = dict.fromkeys(r["family"] for r in rows)
            lines = md[md.index(start):].splitlines()[2:10]
            for family, line in zip(families, lines, strict=True):
                expected = [sum(r[k] == r["target"] and bool(r[k]) for r in rows if r["family"] == family)
                            for k in ("previous", "revised")]
                self.assertEqual([int(v) for v in line.split("|")[2:4]], expected)

    def test_unseen_results_preserve_the_inherited_error(self):
        for method, correct, abstain in (("previous", 12, 19), ("first", 18, 13), ("revised", 17, 14)):
            self.assertEqual(self.stats["validation", method], Counter(
                correct=correct, answerable_releases=correct, wrong=1, invalid_release=1,
                neither=8, abstain=abstain))
        extra = [r for r in self.rows if r["set"] == "validation" and not r["previous"] and r["revised"]]
        self.assertEqual([int(r["row"]) for r in extra], [2, 4, 8, 25, 31])
        self.assertTrue(all(r["revised"] == r["target"] for r in extra))
        errors = [r for r in self.rows if r["outcome"] == "wrong"]
        self.assertEqual([(r["set"], r["row"], r["previous"], r["revised"]) for r in errors],
                         [("validation", "3", "0", "0")])

    def test_posthoc_veto_only_withholds(self):
        changed = [(r["set"], r["row"]) for r in self.rows if r["revised"] != r["posthoc_station_veto"]]
        self.assertEqual(changed, [("validation", "3")])
        for (_, row, *_), record in zip(self.cases, self.rows, strict=True):
            revision = int(record["revised"]) if record["revised"] else None
            self.assertIn(veto(row, revision), (revision, None))
        pair = dict(source="बस अड्डे से", options=["from the bus station", "from the train station"])
        self.assertEqual(veto(pair, 0), 0)
        self.assertIsNone(veto(pair, 1))
        self.assertIsNone(veto(pair, None))
        pair["source"] = "रेलवे स्टेशन से"
        self.assertEqual(veto(pair, 1), 1)
        self.assertIsNone(veto(pair, 0))
