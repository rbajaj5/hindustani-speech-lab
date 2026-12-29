import json
import math
import unittest

from replay import OUTCOMES, POLICIES, scalar, tape
from .compare import ARMS, HERE, compute, read, sha
from .sensitivity import sensitivity
from .voice import LINES


class RitualTest(unittest.TestCase):
    def test_fit(self):
        from .transfer import check_port, fit
        import torch
        torch.set_num_threads(1)
        self.assertLess(max(check_port("cpu")),1e-10)
        obj = read(HERE/"frozen.json")
        self.assertEqual(sha(HERE/"transfer.py"),obj["code"])
        self.assertEqual(len(obj["rows"]),24)
        x=torch.tensor([r["x"] for r in obj["rows"]],dtype=torch.float64)
        y=x.new_tensor([r["y"] for r in obj["rows"]])
        torch.testing.assert_close(fit(x,y),x.new_tensor(obj["weights"]),rtol=1e-9,atol=1e-9)
        for topic,n in obj["leave_one_topic_out_correct_of_four"].items():
            ids=torch.tensor([r["topic"]==topic for r in obj["rows"]])
            weights=fit(x[~ids],y[~ids])
            self.assertEqual(n,int(((x[ids] @ weights>=0)==y[ids]).sum()))

    def test_inputs(self):
        data=read(HERE/"scores.json")
        self.assertEqual(sha(HERE.parent/"speech.py"),data["translation"]["code"])
        clips=read(HERE/"cuts.json")
        rows=data["rows"]
        self.assertEqual(len({r["sha256"] for r in rows}),16)
        for source in clips:
            seen=[r for r in rows if r["talk"]==source["name"]]
            start=0
            for r,cut in zip(seen,source["cuts"],strict=True):
                self.assertEqual(cut,{k:r[k] for k in cut})
                self.assertGreaterEqual(r["start"],start)
                start=r["end"]
                self.assertEqual(set(r["candidates"]),{t["id"] for t in seen})
                for v in r["candidates"].values():
                    self.assertEqual(v["x"][:2],sorted(v["scores"]))
                    self.assertTrue(all(math.isfinite(p) and 0<=p<=1 for p in v["x"]))

    def test_replay(self):
        data=read(HERE/"results.json")
        expected = dict(backend="cuda", **compute(HERE,"cpu",HERE/"frozen.json"))
        self.assertEqual(data,json.loads(json.dumps(expected)))
        for key in ARMS:
            arm=data[key]
            self.assertEqual(len(arm["pairs"]),24)
            for profile in ("routine","lost_payload"):
                for policy in POLICIES:
                    counts=arm[profile][policy]
                    self.assertEqual(24576,sum(counts[o] for o in OUTCOMES))
                    for o in OUTCOMES:
                        self.assertEqual(counts[o],sum(p[profile][policy][o] for p in arm["pairs"].values()))

    def test_veto(self):
        result=read(HERE/"results.json")["transfer"]
        self.assertEqual(result["routine"]["changes"],{"stale -> silence":760,"stale -> intended_option":175})
        g=result["pairs"]["Fire2+Fire3"]
        self.assertEqual(g["routine"]["changes"]["stale -> intended_option"],175)
        row=tape("ritual:Fire2+Fire3",g["versions"],3,"routine")
        self.assertEqual(scalar(row,*POLICIES["timer"]),(1,4308))
        self.assertEqual(scalar(row,*POLICIES["queue"]),(4,6950))
        checked=sensitivity()
        self.assertEqual(checked,read(HERE/"veto.json"))
        veto=checked["veto"]["Fire2"]
        self.assertEqual(veto["timer"]["intended_option"],2813)
        self.assertEqual(veto["queue"]["intended_option"],2813)

    def test_public_timeline(self):
        video=HERE.parent/"videos"
        cues=read(video/"ritual-hindi.json")
        captions=(video/"ritual-hindi.srt").read_text("utf8")
        self.assertEqual([x["key"] for x in cues],list(LINES))
        last=0
        for row in cues:
            self.assertEqual(row["source"],"Kokoro")
            self.assertEqual(row["caption"],LINES[row["key"]])
            self.assertIn(row["caption"],captions)
            self.assertGreater(row["start"],last)
            self.assertGreater(row["end"],row["start"])
            last=row["end"]
        self.assertAlmostEqual(last + .42, 4884/24, delta=1/24)
        for i, key in enumerate(("gayatri","verse","grammar"), start=4):
            self.assertEqual(cues[i]["key"],key)
