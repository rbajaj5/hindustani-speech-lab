"""Offline regression tests. The reference run contains raw outputs, not just totals."""
import hashlib
import json
import unittest

from .anchors import release
from .audit import HERE, decision_csv, decisions, verify
from .retry import decide, guard, mark
from .run_retry import requests


class Guard(unittest.TestCase):
    def setUp(self):
        self.options = ("Does Mira sing only Yaman?", "Is Mira the only one who sings Yaman?")
        self.source = "Kya Mira sirf Yaman gaati hai?"
        self.output = dict(translation=self.options[0], scores=[.9, .9, .95, .97], eos=True)

    def test_focus_and_adverse_scores(self):
        self.assertEqual(guard(self.source, self.options, self.output), 0)
        other = "Kya sirf Mira Yaman gaati hai?"
        self.assertIsNone(guard(other, self.options, self.output))
        self.assertIsNone(guard("Kya Mira bhi Yaman gaati hai?", self.options, self.output))
        self.assertIsNone(guard("Kya Mira sirf Yaman gaati nahi hai?", self.options, self.output))
        self.assertEqual(mark(other), "Kya sirf [Mira] Yaman gaati hai? =>")
        self.assertEqual(mark("क्या मीरा सिर्फ़ राग यमन गाती है?"),
                         "क्या मीरा सिर्फ़ [राग यमन] गाती है? =>")

    def test_incomplete_low_ambiguous_or_changed(self):
        for changes in (dict(eos=False), dict(scores=[.69, .96, .99, .99]),
                        dict(translation="Does Mira sing Yaman?"),
                        dict(translation="Does Mira sing only Kafi?"),
                        dict(translation="Does Mira sing only Yaman tonight?"),
                        dict(translation="Is Mira alone singing Yaman?")):
            self.assertIsNone(guard(self.source, self.options, {**self.output, **changes}))
        self.assertIsNone(guard(self.source, [self.options[0]]*2, self.output))
        with self.assertRaises(ValueError):
            guard(self.source, self.options, dict(self.output, scores=[.9]*3))

    def test_quotation(self):
        source = "‘Tara Yaman gaati hai’ se aapka kya matlab hai?"
        options = ("Tara sings Yaman.", "What do you mean by ‘Tara sings Yaman’?")
        right = dict(self.output, translation=options[1])
        for wrong in (options[0], 'What does "Tara sings Yaman" mean?',
                      'What do you mean by "Tara Yaman gaati hai"?',
                      'What do you mean by "Tara sings"?'):
            record = dict(self.output, translation=wrong)
            self.assertIsNone(guard(source, options, record))
            self.assertEqual(decide(source, options, record, right), (1, "retry"))
            self.assertEqual(decide(source, options, right, record), (1, "first"))

    def test_wrong_name_perfect_score(self):
        options = ("Meera sings Raag Marwa.", "What do you mean by ‘Meera sings Raag Marwa’?")
        model = dict(translation=options[0], eos=True, scores=[1., 1., 0., 0.])
        for wrong in ("नीलम राग मारवा गाती है।", "Meera Raag Kafi gaati hai."):
            self.assertEqual(guard(wrong, options, model), 0)  # exposed failure
            self.assertIsNone(release(wrong, options, model))
        self.assertEqual(release("मीरा राग मारवा गाती है।", options, model), 0)


class Evidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads((HERE / "gpu.json").read_bytes())
        cls.extra = json.loads((HERE / "challenge.json").read_bytes())

    def test_provenance(self):
        for run in self.data, self.extra:
            env = run["environment"]
            for name, digest in env["experiment"].items():
                self.assertEqual(hashlib.sha256((HERE / name).read_bytes()).hexdigest(), digest)
        work = requests("BASE ")
        self.assertEqual(len(work), 128)
        for i, key, prompt, options in work:
            row = self.data["rows"][i]
            self.assertEqual(list(options), row["options"])
            self.assertIn(key, row)
            self.assertTrue(all(opt not in prompt for opt in options))
            if key == "base":
                self.assertEqual(prompt, "BASE " + row["source"])

    def test_report(self):
        results = verify(self.data, self.extra)
        self.assertEqual(decision_csv(self.data["rows"] + self.extra["rows"]),
                         (HERE / "decisions.csv").read_text(encoding="utf8"))
        totals = results["totals"]
        self.assertEqual(totals["original"]["base"], dict(correct=2, wrong=0, abstain=14))
        self.assertEqual(totals["original"]["guard_only"], dict(correct=3, wrong=0, abstain=13))
        self.assertEqual(totals["original"]["final"], dict(correct=12, wrong=0, abstain=4))
        self.assertEqual(totals["transfer"]["final"], dict(correct=7, wrong=0, abstain=9))
        self.assertEqual(totals["neither"]["final"]["abstain"], 8)
        self.assertEqual(totals["same_form"]["final"], dict(correct=8, wrong=0, abstain=4))
        self.assertEqual(totals["same_neither"]["final"]["abstain"], 4)
        self.assertEqual(results["order_checks"], 56)
        self.assertEqual(results["injected"], 68)
        self.assertEqual(results["injected_before_names"], 24)
        self.assertEqual(results["injected_releases"], 0)
        for method in totals.values():
            self.assertEqual(method["source_only"]["wrong"], 0)
        self.assertEqual(results["original_transitions"],
                         [["abstain", "retry", "correct", 9], ["abstain", "first", "correct", 1],
                          ["abstain", "defer", "abstain", 4], ["correct", "first", "correct", 2]])

    def test_no_labels_needed_for_decisions(self):
        for row in self.data["rows"] + self.extra["rows"]:
            without = {k: v for k, v in row.items() if k not in ("target", "set")}
            self.assertEqual(decisions(without), decisions(row))
