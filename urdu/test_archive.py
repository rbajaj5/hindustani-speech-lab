import json
import unittest

from .compare import HERE, read, compute, digest
from replay import OUTCOMES, POLICIES, TRIALS, scalar, tape


class ArchiveTest(unittest.TestCase):
    def test_grounding(self):
        scores = read(HERE/"scores.json")
        speech = read(HERE/"speech.json")
        source = read(HERE/"manifest.json")
        self.assertEqual(speech["evidence"], digest(HERE/"manifest.json"))
        self.assertEqual(speech["code"], digest(HERE.parent/"speech.py"))
        self.assertEqual(len({r["sha256"] for r in source["items"]}), 8)
        self.assertEqual(len({r["source_sha256"] for r in source["items"]}), 2)
        for clip, model, row in zip(source["items"], speech["rows"], scores["rows"], strict=True):
            self.assertEqual(clip, {k:row[k] for k in clip})
            self.assertEqual(clip["file"], model["file"])
            self.assertEqual(row["english"], model["translation"])
            self.assertEqual(len(row["scores"]), 4)
            self.assertEqual(row["complete"], model["token_ids"][-1] == 3)

    def test_replay(self):
        results = read(HERE/"results.json")
        fresh = compute(HERE,"cpu")
        self.assertEqual(results, dict(backend="cuda",scalar_checked=True,**json.loads(json.dumps(fresh))))
        self.assertEqual(len(results["pairs"]), 12)
        for scene in ("routine","lost_payload"):
            for arm in POLICIES:
                total = results[scene]["pooled"][arm]
                self.assertEqual(sum(total[k] for k in OUTCOMES),12*TRIALS)
                for k in OUTCOMES:
                    self.assertEqual(total[k],sum(g[scene][arm][k] for g in results["pairs"].values()))

    def test_film_numbers(self):
        data = read(HERE/"results.json")
        pair = data["pairs"]["Lucknow 1B+2B"]
        events = tape(pair["topic"],pair["versions"],66,"routine")
        self.assertEqual(events[:5],(1992,4575,2902,2199,9500))
        self.assertEqual(scalar(events,*POLICIES["timer"]),(1,3192))
        self.assertEqual(scalar(events,*POLICIES["queue"]),(4,5775))
        self.assertEqual(data["routine"]["pooled"]["changes"],
                         {"stale -> silence":926,"stale -> intended_option":386})
        self.assertEqual(data["lost_payload"]["pooled"]["changes"], {"stale -> silence":1314})
        self.assertEqual([name for name,g in data["pairs"].items()
                          if g["routine"]["changes"].get("stale -> intended_option")],
                         ["Hyderabad 1B+2B","Lucknow 1B+2B"])

    def test_captions(self):
        folder = HERE.parent/"videos"
        timeline = read(folder/"urdu-timeline.json")
        captions = (folder/"urdu-playback.srt").read_text("utf8")
        clips = {r["file"][:-4]:r for r in read(HERE/"manifest.json")["items"]}
        originals = []
        end = 0
        for cue in timeline:
            self.assertLess(end,cue["start_s"])
            end = cue["stop_s"]
            self.assertIn(cue["caption"],captions)
            if cue["source"] == "Kokoro":
                continue
            code = cue["source"].split()[-1]
            originals.append(code)
            self.assertIn(clips[code]["option"],cue["caption"])
            a,b = clips[code]["seconds"]
            self.assertAlmostEqual(b-a,end-cue["start_s"],places=3)
        self.assertEqual(originals,["HYD1A","HYD1B","LKO2A","LKO2B"])
        self.assertLess(end,3669/24)
