import json
import unittest
from collections import Counter

from .study import HERE, normalized, replay


class Rigveda(unittest.TestCase):
    def test_windows(self):
        rows = json.loads((HERE / "results.json").read_text("utf8"))["recordings"]
        self.assertEqual(len({r["sha256"] for r in rows}), 7)
        self.assertEqual(sum(len(r["windows_s"]) for r in rows), 8)
        self.assertEqual(rows[-1]["vnh"], ["b01_h136_03_vnh_b", "b01_h136_03_vnh_c"])
        self.assertEqual(normalized("दि॒वेदि॑वे"), "दिवेदिवे")
        self.assertNotEqual(normalized("दिवेदिवे"), normalized("दिवे"))

    def test_timeout_and_identity(self):
        for identical in [True, False]:
            self.assertEqual(replay("a", "queue", identical, None), "defer")
            for key, delay, decision in [
                ("a", 300, "suppress"),
                ("b", 300, "play"),
                ("b", 301, "defer"),
            ]:
                self.assertEqual(
                    replay("a", "queue", identical, {"delay_ms": delay, "key": key}),
                    decision,
                )

    def test_all_events(self):
        data = json.loads((HERE / "results.json").read_text("utf8"))
        self.assertEqual(len(data["trials"]), 96)
        for mode, totals in data["totals"].items():
            rows = [r for r in data["trials"] if r["mode"] == mode]
            self.assertEqual(
                Counter(r["kind"] for r in rows),
                {"different_position": 8, "authorized_replay": 8, "retry": 8},
            )
            for p, score in totals.items():
                self.assertEqual(sum(score.values()), 24)
                for row in rows:
                    self.assertEqual(
                        row["actions"][p],
                        replay(row["first"], p, row["cosine"] >= 0.999, row["proof"]),
                    )
                self.assertEqual(
                    score["correct"],
                    sum(r["required"] == r["actions"][p] for r in rows),
                )
