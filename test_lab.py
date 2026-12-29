import csv
import json
import hashlib
import unittest
import wave
from pathlib import Path
from replay import select, scalar, run, load, NEVER, TRIALS, OUTCOMES


def read(path):
    return json.loads(Path(path).read_text(encoding="utf8"))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


class Lab(unittest.TestCase):
    def test_coverage(self):
        with open("sources/coverage.csv",encoding="utf8") as f:
            rows=list(csv.DictReader(f))
        self.assertEqual(len({r["iso2"] for r in rows}),249)
        self.assertEqual({r["iso2"]:int(r["included_speech_clips"]) for r in rows
                          if int(r["included_speech_clips"])},{"IN":12,"PK":4})
        for k in ("hyderabad","awadhi","braj"):
            urls=read("sources/"+k+".json")
            self.assertEqual(len(set(urls)),100)
            self.assertTrue(all(s.startswith("https://boli.unreal-tece.co.in/showcase/") for s in urls))
        bulletins=read("sources/bulletins.json")
        self.assertEqual(len({b["link"] for b in bulletins}),36)
        for city in ("Hyderabad","Lucknow"):
            self.assertEqual(sum(b["city"]==city and b["language"]=="Urdu" for b in bulletins),12)

    def test_audio(self):
        meta=read("audio/manifest.json")
        out=read("results/speech.json")
        self.assertEqual(sha("speech.py"),out["code"])
        self.assertEqual(sha("audio/manifest.json"),out["evidence"])
        self.assertEqual(len(meta["items"]),8)
        ids={}
        for r,x in zip(meta["items"],out["rows"],strict=True):
            ids.setdefault(r["id"],set()).add(r["language"])
            self.assertEqual(r["file"],x["file"])
            self.assertTrue(x["translation"])
            path="audio/"+r["file"]
            self.assertEqual(sha(path),r["sha256"])
            with wave.open(path) as f:
                self.assertEqual(f.getparams()[:4],(1,2,16000,r["samples"]))
        self.assertEqual(len(ids),4)
        self.assertTrue(all(v=={"hi_in","ur_pk"} for v in ids.values()))

    def test_closed_choice(self):
        self.assertIsNone(select([.8,.8,.9,.9],True))
        self.assertIsNone(select([.8,.6,.9,.1],True))
        self.assertIsNone(select([.8,.9,.1,.1],False))
        self.assertEqual(select([.1,.1,.8,.9],True),1)
        self.assertEqual(select([.8,.9,.1,.1],True),0)
        with self.assertRaises(ValueError):
            select([float("nan")]*4,True)

    def test_pending(self):
        row=(700,NEVER,900,800,9500,1,1,1,1)
        self.assertEqual(scalar(row,1200,False),(1,1900))
        self.assertEqual(scalar(row,1200,True),(0,-1))
        self.assertEqual(scalar((700,2000,900,800,9500,1,1,1,0),1200,True),(3,3200))

    def test_gpu_replay(self):
        d=read("results/queue.json")
        self.assertEqual(d["sha256"]["replay.py"],sha("replay.py"))
        self.assertEqual(d["sha256"]["translations.json"],sha("results/translations.json"))
        groups=load(Path("results"))
        self.assertEqual(sum(map(len,groups.values())),20)
        self.assertEqual(d["results"],run(Path("results"),"cpu"))
        for k,r in d["results"].items():
            for profile in ("routine","lost_payload"):
                for p in ("timer","queue"):
                    self.assertEqual(sum(r[profile][p][o] for o in OUTCOMES),len(groups[k])*TRIALS)
            self.assertEqual(r["lost_payload"]["timer"]["intended_option"],
                             r["lost_payload"]["queue"]["intended_option"])
        self.assertEqual(d["results"]["dakhini_draft"]["routine"]["paired_changes"]["stale -> wrong_option"],93)
