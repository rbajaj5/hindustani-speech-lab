"""Paired timing simulation derived from rbajaj5/assured-speech-translation
regional/replay.py at 6cf5f4b. Candidate labels are for offline scoring only.
"""
import argparse
import json
import random
import math
import hashlib
from collections import Counter
from pathlib import Path
from prompts import cases

SEED=281226
TRIALS=1024
NEVER=10**7
POLICIES={"timer":(1200,False),"queue":(1200,True)}
SCENARIOS={"routine":(.5,.05,.05,9500),"lost_payload":(.5,.05,1,9500)}
OUTCOMES=("silence","stale","revised_later","wrong_option","intended_option")
CUT=.70


def select(scores,complete):
    """Only select an option when it alone clears both entailment tests."""
    if len(scores)!=4 or not all(math.isfinite(x) and 0<=x<=1 for x in scores):
        raise ValueError("Invalid score vector")
    good=[i for i in range(2) if min(scores[2*i:2*i+2])>=CUT]
    return good[0] if complete and len(good)==1 else None


def tape(topic, versions, index, scene):
    # Each scenario reuses identical uniform draws. Per-topic deterministic, not hardware random.
    seed = f"{SEED}|{topic}|{index}"
    rng = random.Random(seed)
    prob,miss_header,miss_payload,budget = SCENARIOS[scene]
    revised = rng.random()<prob
    issue_time = rng.randint(500,6500)
    published = issue_time if revised else NEVER
    missing = rng.random()<miss_header
    latency = rng.randint(50,900)
    notice = NEVER if missing or not revised else published + latency
    lost = rng.random()<miss_payload
    first = index%2
    def arrival(v):
        allow,ok,a,b = versions[v]
        return max(a+rng.randint(0,2400), b+rng.randint(0,2400)),allow,ok
    a,pass0,ok0 = arrival(first)
    b,pass1,ok1 = arrival(1-first)
    return (a, published+b if revised and not lost else NEVER,
            min(notice,NEVER), published, budget, int(pass0), int(pass1), int(ok0), int(ok1))


def scalar(row,wait,aware):
    """Independent event-level oracle. Only the scorer accesses issue time and gold."""
    a,b,notice,pub,limit,ok0,ok1,score0,score1 = row
    ready = sorted([(a,0,ok0),(b,1,ok1)],key=lambda t:(t[0],-t[1]))
    for at,version,eligible in ready:
        play = at+wait
        if play>limit or not eligible:
            continue
        if aware and version==0 and min(notice,b)<=play:
            continue
        if version==0 and pub<=play:
            return 1,play
        if version==0 and pub<NEVER:
            return 2,play
        return (4 if (score1 if version else score0) else 3),play
    return 0,-1


def replay(rows,device):
    if device=="cpu":
        return {k:[scalar(r,*policy) for r in rows] for k,policy in POLICIES.items()}
    import torch
    torch.cuda.set_per_process_memory_fraction(.25)
    arr = torch.tensor(rows,dtype=torch.int64,device="cuda")
    a,b,notice,pub,limit,ok0,ok1,score0,score1 = arr.T
    result = {}
    for k,(wait,aware) in POLICIES.items():
        x = torch.where(ok0.bool(),a+wait,NEVER)
        y = torch.where(ok1.bool(),b+wait,NEVER)
        if aware:
            x = torch.where(torch.minimum(notice,b)<=x,NEVER,x)
        first = x<y
        when = torch.minimum(x,y)
        match = torch.where(first,score0,score1)
        outcome = torch.where(when>limit,0,torch.where(first & (pub<=when),1,
                  torch.where(first & (pub<NEVER),2,3+match)))
        result[k] = list(map(tuple,torch.stack([outcome,torch.where(when>limit,-1,when)],1).cpu().tolist()))
        assert result[k]==[scalar(r,wait,aware) for r in rows],k

    return result


def load(folder):
    meta=json.loads((folder/"environment.json").read_text(encoding="utf8"))
    for name in ("inference.py","prompts.py"):
        assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==meta["code"][name]
    records=json.loads((folder/"translations.json").read_text(encoding="utf8"))
    it=iter(records)
    groups={}
    for track,topic,options,sources in cases():
        entries=[]
        for i,s in enumerate(sources):
            r=next(it)
            assert (r["track"],r["topic"],r["source"],r["version"])==(track,topic,s,i)
            chosen=select(r["scores"],r["eos"])
            entries.append(dict(source=s,translation=r["translation"],choices=options,selected=chosen,intended=i))
        groups.setdefault(track,{})[topic]=entries
    assert next(it,None) is None
    return groups


def run(folder,device):
    groups=load(folder)
    result={}
    for track,d in groups.items():
        options=[c for pair in d.values() for c in pair]
        counts=Counter("abstain" if c["selected"] is None else
                       "intended" if c["selected"]==c["intended"] else "wrong" for c in options)
        result[track]={"options":dict(counts)}
        for scene in SCENARIOS:
            rows=[]
            for name,cases_ in d.items():
                # A controlled timing model, not an ASR or hardware benchmark.
                versions=[(c["selected"] is not None,c["selected"]==c["intended"],800,800) for c in cases_]
                rows.extend(tape(name,versions,i,scene) for i in range(TRIALS))
            outputs=replay(rows,device)
            summary={}
            for policy,decisions in outputs.items():
                c=Counter(OUTCOMES[i] for i,_ in decisions)
                summary[policy]={k:c[k] for k in OUTCOMES}
            summary["paired_changes"]=dict(Counter(OUTCOMES[a]+" -> "+OUTCOMES[b]
                for (a,_),(b,_) in zip(outputs["timer"],outputs["queue"],strict=True) if a!=b))
            result[track][scene]=summary
    return result


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--folder",type=Path,default=Path("results"))
    ap.add_argument("--cuda",action="store_true")
    args=ap.parse_args()
    dest=args.folder/"queue.json"
    if args.cuda:
        import torch
        import subprocess
        gpu=subprocess.check_output(["nvidia-smi","--query-gpu=memory.used,utilization.gpu",
             "--format=csv,noheader,nounits"],text=True).strip()
        used,busy=map(int,gpu.split(","))
        if used>1200 or busy>15:
            raise RuntimeError("GPU busy; defer")
        assert not dest.exists()
        results=run(args.folder,"cuda")
        artifact=dict(device=torch.cuda.get_device_name(),cuda=torch.version.cuda,seed=SEED,
                      threshold=CUT,profiles=SCENARIOS,trials=TRIALS,policies=POLICIES,
                      sha256={f.name:hashlib.sha256(f.read_bytes()).hexdigest() for f in
                              [Path(__file__),args.folder/"translations.json"]},results=results)
        dest.write_bytes((json.dumps(artifact,indent=2)+"\n").encode())
    else:
        result=json.loads(dest.read_text(encoding="utf8"))
        assert result["results"]==run(args.folder,"cpu")
        print("Saved queue results reproduced on CPU.")
