"""Verify the published Marwa run offline using only the Python standard library."""
import json
import unittest
from pathlib import Path

from replay import select
from .study import controls, replay_cases


HERE = Path(__file__).parent


def read(name):
    return json.loads((HERE / name).read_text(encoding="utf8"))


class Marwa(unittest.TestCase):
    def test_pairs(self):
        for track, topic, _, (first, second) in controls():
            with self.subTest(track=track, topic=topic):
                if topic == "focus":
                    only = "sirf" if track.startswith("roman") else "सिर्फ़"
                    a, b = first.split(), second.split()
                    self.assertEqual((a.pop(2), b.pop(1)), (only, only))
                    self.assertEqual(a, b)
                else:
                    self.assertEqual(topic, "echo")
                    self.assertTrue(second.startswith(f"‘{first[:-1]}’"))

    def test_saved_choices(self):
        rows = read("controls.json")["text"]
        expected = [
            (track, topic, version, sentence, list(options))
            for track, topic, options, sources in controls()
            for version, sentence in enumerate(sources)
        ]
        self.assertEqual(len(rows), 16)
        accepted = []
        for row, inputs in zip(rows, expected, strict=True):
            fields = ("track", "topic", "version", "source", "options")
            self.assertEqual(tuple(row[k] for k in fields), inputs)
            self.assertTrue(row["translation"] and row["eos"])
            choice = select(row["scores"], row["eos"])
            self.assertEqual(row["choice"], choice)
            if choice is not None:
                self.assertEqual(choice, row["version"])
                accepted.append(inputs[:3])
        self.assertCountEqual(accepted, [
            ("devanagari", "echo", 0), ("devanagari_raag", "focus", 0)
        ])

    def test_synthetic_receipts(self):
        saved = read("controls.json")["replay"]
        self.assertEqual(saved, replay_cases())
        self.assertEqual([row["queue"] for row in saved],
                         ["play", "suppress", "defer", "defer"])

    def test_pinned_models(self):
        run = read("environment.json")
        lab = read("../results/environment.json")
        for key in ("models", "weights"):
            self.assertEqual(run[key], lab[key])
