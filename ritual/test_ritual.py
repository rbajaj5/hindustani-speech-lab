import json
import math
import unittest

from replay import OUTCOMES, POLICIES, scalar, tape
from .compare import ARMS, HERE, compute, read, sha
from .sensitivity import sensitivity
from .voice import LINES
from . import repeat, probe
from .listen import AFTER, EXAMPLES, build
from . import blind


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
        expected=dict(LINES)
        expected.update({k:v[-1] for k,v in EXAMPLES.items()})
        expected.update(play_verse="[Synthetic voice] vinaśyati, vinaśyati",
                        play_retry="[Synthetic voice] vinaśyati")
        keys=list(LINES)
        for name,key in [*AFTER.items(),("packets","play_verse"),("again","play_retry")]:
            keys.insert(keys.index(name)+1,key)
        self.assertEqual([x["key"] for x in cues],keys)
        last=0
        for row in cues:
            k=row["key"]
            self.assertEqual(row["source"],"Kokoro" if k in LINES else
                             "Su-srota train "+EXAMPLES[k][1] if k in EXAMPLES else "Kokoro hf_alpha")
            self.assertEqual(row["caption"],expected[row["key"]])
            self.assertIn(row["caption"],captions)
            self.assertGreater(row["start"],last)
            self.assertGreater(row["end"],row["start"])
            last=row["end"]
        self.assertAlmostEqual(last + .42, 15633/24, delta=1/24)
        for i, key in enumerate(("gayatri","verse","grammar"), start=keys.index("opening")+4):
            self.assertEqual(cues[i]["key"],key)

    def test_waveform_experiment(self):
        import numpy as np
        result=read(HERE/"blind.json")["test"]
        self.assertEqual(result["code"],sha(HERE/"blind.py"))
        self.assertEqual(result["manifest"],sha(HERE/"recitals/manifest.json"))
        self.assertEqual(len(result["rows"]),53)
        seen={}
        for row in result["rows"]:
            key=(row["kind"],row["source"])
            self.assertNotIn(key,seen)
            seen[key]=row
            self.assertEqual(row["action"],"review" if row["peak"]>=blind.CUT else "pass")
        for idx in blind.TOKENS:
            self.assertEqual(seen["exact_retry",str(idx)]["input_sha256"],
                             seen["intentional_copy",str(idx)]["input_sha256"])
        for key,(row,a) in build().items():
            if key=="human_1015":
                score=next(r for r in read(HERE/"fusion_result.json")["replay"]["rows"]
                           if r["source"]==1015 and r["ratio"]==100)
                self.assertEqual(row["input_sha256"],score["input_sha256"])
                self.assertTrue(score["decisions"]["embedding"])
                self.assertFalse(score["decisions"]["fused"])
            elif key=="human_compare":
                saved=read(HERE/"embeddings.json")
                example=next(r for r in saved["rows"] if r["group"]=="pitch"
                             and r["source"]=="2072" and r["ratio"]=="106")
                self.assertEqual(row["input_sha256"],example["input_sha256"])
                self.assertLess(example["results"]["stem"]["cost"],saved["cuts"]["stem"])
            elif key=="human_false":
                fresh=read(HERE/"warp_check.json")
                recorded=next(r for r in fresh["rows"] if (r["kind"],r["source"])==EXAMPLES[key][:2])
                self.assertEqual(row["input_sha256"],recorded["input_sha256"])
                self.assertLessEqual(row["dtw"],fresh["summary"]["cut"])
            else:
                self.assertEqual(row,seen[EXAMPLES[key][:2]])
            self.assertAlmostEqual(len(a)/48000,row["seconds"])
            self.assertLess(np.abs(a).max(),1)
        self.assertEqual(blind.scan(np.zeros(7000),"cpu"),(0.,None,None))
        with self.assertRaises(ValueError):
            blind.scan(np.array([np.nan]),"cpu")
        pulse=np.random.default_rng(72).normal(size=blind.WINDOW)
        x=np.r_[pulse,np.zeros(1773),pulse]
        score,left,right=blind.scan(x,"cpu")
        self.assertAlmostEqual(score,1.)
        self.assertEqual(right-left,4333)

    def test_banded_alignment(self):
        import numpy as np
        import torch
        from . import warp
        rng=np.random.default_rng(804)
        for width in (1,3,11):
            values=rng.random((5,51,width))
            rigid,dtw=warp.solve(torch.from_numpy(values))
            self.assertTrue(torch.all(dtw<=rigid+1e-10))
            for mat,cost in zip(values,dtw,strict=True):
                checked,path=warp.path(mat)
                self.assertAlmostEqual(float(cost),checked,places=11)
                self.assertEqual((path[0][0],path[-1][0]),(0,50))
                trace=sum(mat[i,k+width//2] for i,k in path)
                for (i,k),(j,l) in zip(path,path[1:]):
                    self.assertIn((j-i,j+l-i-k),((1,1),(1,0),(0,1)))
                    trace+=warp.PENALTY*(k!=l)
                self.assertAlmostEqual(trace/51,checked,places=11)
        self.assertIsNone(warp.scan(np.zeros(16000),"cpu"))
        self.assertIsNone(warp.scan(np.ones(20),"cpu"))
        with self.assertRaises(ValueError):
            warp.scan(np.array([np.inf]),"cpu")

    def test_warp_evidence(self):
        from . import warp, warp_check, tempo
        base=read(HERE/"blind.json")["test"]
        study=read(HERE/"warp.json")["test"]
        follow=read(HERE/"warp_check.json")
        pitch=read(HERE/"tempo.json")
        for name,summary in [("warp",study),("warp_check",follow["summary"]),("tempo",pitch["summary"])]:
            self.assertEqual(summary["code"],sha(HERE/(name+".py")))
        self.assertEqual(study["config"],warp.CONFIG)
        self.assertEqual(study["baseline"],sha(HERE/"blind.json"))
        self.assertEqual(follow["summary"]["first_run"],sha(HERE/"warp.json"))
        self.assertEqual(follow["summary"]["manifest"],sha(HERE/"warp_audio/manifest.json"))
        self.assertEqual(pitch["summary"]["prior"],sha(HERE/"warp_check.json"))
        self.assertEqual(follow["summary"]["cut"],warp_check.STRICT)
        self.assertEqual(follow["summary"]["development"],warp_check.summarize(study["rows"]))
        self.assertEqual(follow["summary"]["follow_up"],warp_check.summarize(follow["rows"]))
        self.assertEqual(pitch["summary"]["groups"],warp_check.summarize(pitch["rows"]))
        known={(r["source"],r["kind"]):r for r in base["rows"]}
        for r in study["rows"]:
            ref=known.pop((r["source"],r["kind"]))
            self.assertEqual(r["input_sha256"],ref["input_sha256"])
            self.assertEqual(r["actions"]["baseline"],ref["action"])
            for method in ("rigid","dtw"):
                self.assertEqual(r["actions"][method]=="review",r[method]<=warp.CUT)
            if r["kind"]=="stretch_retry":
                self.assertGreater(r["inside_fraction"],.94)
        self.assertFalse(known)
        inputs={r["input_sha256"] for r in study["rows"]}
        self.assertTrue(inputs.isdisjoint(r["input_sha256"] for r in follow["rows"]))
        for item in read(HERE/"warp_audio/manifest.json")["items"]:
            self.assertEqual(item["sha256"],sha(HERE/"warp_audio"/item["file"]))
        rows={(r["source"],r["kind"]):r for r in follow["rows"] if r["kind"]!="natural"}
        self.assertEqual(len(rows),24)
        for r in pitch["rows"]:
            other=rows.pop((r["source"],r["kind"]))
            self.assertNotEqual(other["input_sha256"],r["input_sha256"])
            for hit,name in ((other,"resample_overlap"),(r,"overlap")):
                self.assertLessEqual(hit["dtw"],hit["rigid"])
                if hit["dtw"]<=warp_check.STRICT:
                    self.assertGreater(r[name],.5)
        self.assertFalse(rows)
        source={"first":0,"second":1000,"offsets":[[0,0],[767,0]]}
        self.assertEqual(tempo.coverage(source,0,3003,3072),round(3003/3072,5))

    def test_embedding_dtw(self):
        import torch
        from . import embeddings as e
        torch.set_num_threads(2)
        self.assertIsNone(e.pair_indices(torch.zeros(12000)))
        self.assertIsNone(e.pair_indices(torch.zeros(0)))
        g=torch.Generator().manual_seed(404)
        x=torch.randn(130*e.HOP,generator=g)
        z=torch.randn(130,16,generator=g)
        pairs=e.pair_indices(x)
        self.assertTrue(torch.all((pairs[:,1]-pairs[:,0])>=e.LOW))
        z[70:94]=z[10:34]
        direct=e.search(z,pairs)
        self.assertAlmostEqual(direct["cost"],0,places=6)
        self.assertEqual((direct["first"],direct["second"]),(10*e.HOP,70*e.HOP))
        z[79:95]=z[18:34]
        warped=e.search(z,pairs)
        self.assertLess(warped["cost"],warped["fixed"])
        self.assertGreater(warped["steps"],e.N)
        self.assertEqual(e.overlap(warped,(10*e.HOP,70*e.HOP-997,25*e.HOP)),1.0)

    def test_embedding_results(self):
        from . import embeddings as e
        data=read(HERE/"embeddings.json")
        for name,value in data["metadata"]["hashes"].items():
            self.assertEqual(sha(HERE/name),value)
        self.assertEqual(data["metadata"]["params"],e.PARAMS)
        self.assertEqual(data["cuts"],e.calibration(data["development"]))
        self.assertEqual(data["counts"],e.summarize(data["rows"],data["cuts"]))
        self.assertEqual(len({r["source"] for r in data["development"]}),9)
        self.assertTrue({r["source"] for r in data["development"]}.isdisjoint(
            r["source"] for r in data["rows"]))
        base={r["input_sha256"]:r for name in ("warp_check.json","tempo.json")
              for r in read(HERE/name)["rows"]}
        self.assertEqual(len(base),56)
        for r in data["rows"]:
            old=base.pop(r["input_sha256"])
            self.assertEqual((old["source"],old["kind"],old["dtw"]),
                             (r["source"],r["ratio"],r["wave"]))
            for hit in r["results"].values():
                self.assertLessEqual(hit["cost"],hit["fixed"])
                self.assertEqual(len(hit["path"]),hit["steps"])
        self.assertFalse(base)

    def test_fresh_embeddings(self):
        from . import embedding_check as follow
        a=read(HERE/"embedding_check.json")
        m=a["summary"]
        self.assertEqual(m["prior"],sha(HERE/"embeddings.json"))
        self.assertEqual(m["cut"],follow.CUT)
        self.assertEqual(m["code"],sha(HERE/"embedding_check.py"))
        self.assertEqual(m["manifest"],sha(follow.AUDIO/"manifest.json"))
        self.assertEqual(m["counts"],follow.summarize(a["rows"]))
        self.assertEqual(len(a["rows"]),32)
        trained=read(HERE/"embeddings.json")
        seen={r["input_sha256"] for r in trained["development"]+trained["rows"]}
        self.assertTrue(seen.isdisjoint(r["input_sha256"] for r in a["rows"]))
        for item in read(follow.AUDIO/"manifest.json")["items"]:
            self.assertEqual(item["sha256"],sha(follow.AUDIO/item["file"]))
            rows=[r for r in a["rows"] if r["source"]==item["index"]]
            self.assertEqual(sorted(r["ratio"] for r in rows),[97,100,103,106])
        self.assertEqual([r["source"] for r in a["rows"] if r["group"]=="natural"
                          and r["cost"]<=m["cut"]],[1015])
        self.assertEqual([r["source"] for r in a["rows"] if r["group"]=="pitch"
                          and r["cost"]<=m["cut"]<r["fixed"]],[1573])

    def test_local_waveform(self):
        from . import fragment, fusion_rule
        import numpy as np
        import torch
        torch.set_num_threads(2)
        x=np.random.default_rng(211).standard_normal(16000)
        x[9032:12872]=x[1000:4840]*.73
        hit=dict(first=1000,second=9000)
        stats=fragment.local_audio(x,hit,"cpu")
        self.assertEqual(stats["shifts"],[32]*7)
        self.assertEqual(stats["peaks"],[1.]*7)
        self.assertEqual(fragment.local_audio(np.zeros_like(x),hit,"cpu")["median"],-1.)
        for cost,sim,flag in [(.05,.70,True),(.0501,.99,False),(.02,.699,False)]:
            self.assertEqual(fusion_rule.decide(cost,.2,.3,sim)["fused"],flag)

    def test_fusion_evidence(self):
        from . import fusion_rule as rule
        from statistics import median
        data=read(HERE/"fusion_result.json")
        for k,h in data["provenance"].items():
            self.assertEqual(sha(HERE/k),h)
        seen=set()
        for key in ("replay","fresh"):
            measured=read(HERE/("fusion_"+key+".json"))
            for k,h in measured["provenance"].items():
                self.assertEqual(sha(HERE/k),h)
            rows=data[key]["rows"]
            self.assertEqual(len(rows),32)
            self.assertEqual(len({r["source"] for r in rows}),8)
            self.assertEqual(rule.summary(rows),data[key]["counts"])
            for r,input_row in zip(rows,measured["rows"],strict=True):
                self.assertEqual(r["input_sha256"],input_row["input_sha256"])
                self.assertNotIn(r["input_sha256"],seen)
                seen.add(r["input_sha256"])
                self.assertEqual(len(r["peaks"]),7)
                self.assertEqual(median(r["peaks"]),r["median"])
                vote=sum(z>=.7 for z in r["peaks"])>=4
                self.assertEqual(r["decisions"]["fused"],vote and r["embedding"]<=.05)
        for item in read(HERE/"fusion_audio/manifest.json")["items"]:
            self.assertEqual(sha(HERE/"fusion_audio"/item["file"]),item["sha256"])
        self.assertEqual(data["replay"]["counts"]["fused"],dict(located=24,flagged=24,false_alarms=0))
        self.assertEqual(data["fresh"]["counts"]["fused"],dict(located=22,flagged=22,false_alarms=1))
        self.assertTrue(all(r["decisions"]["fused"]==r["decisions"]["embedding"]
                            for r in data["fresh"]["rows"]))
        self.assertFalse(next(r for r in data["previous_originals"] if r["source"]==2072)["flagged"])

    def test_occurrences(self):
        first=(10,10,5,1)
        for second,answer in [((20,20,4,1),(21,20)), ((20,20,5,1),(1,20)),
                              ((20,20,5,2),(0,20)), ((20,20,0,1),(0,20)),
                              ((20,1200,4,1),(21,1200)), ((20,1201,4,1),(0,1200))]:
            self.assertEqual(repeat.scalar([first,second])["queue"],answer)
        schedules=list(repeat.tapes())
        make=lambda k,pos:repeat.batch(schedules,k,pos)
        self.assertEqual(make("stripped",(4,5)),make("stripped",(4,4)))
        self.assertEqual(make("intact",(4,5)),make("retry_renumbered",(4,4)))
        self.assertEqual(make("intact",(4,4)),make("collision",(4,5)))

    def test_repetition_replay(self):
        artifact=read(HERE/"repeat.json")
        self.assertEqual(json.loads(json.dumps(repeat.run("cpu"))),artifact["test"])
        self.assertEqual(artifact["scalar_checks"],204800)
        for case in ("verse","retry"):
            profiles=artifact["test"]["profiles"]
            counts=profiles["delayed"][case]["counts"]
            self.assertEqual(counts["queue"]["exact"],2939)
            self.assertEqual(counts["queue"]["hold"],1157)
            self.assertLess(counts["queue"]["mean_extra_wait_ms"],counts["deadline"]["mean_extra_wait_ms"])
            for k in repeat.LABELS:
                self.assertEqual(counts["queue"][k],counts["deadline"][k])
            self.assertEqual(profiles["intact"][case]["counts"]["queue"]["exact"],4096)
            self.assertEqual(profiles["stripped"][case]["counts"]["queue"]["hold"],4096)

    def test_prompt_evidence(self):
        saved=read(HERE/"probe.json")
        self.assertEqual(saved["code"],sha(HERE/"probe.py"))
        self.assertEqual(saved["rows"]["retry"]["output"],"TWO")
        for name,pos in probe.PROBES.items():
            self.assertEqual(saved["rows"][name]["input"],probe.message(pos))
