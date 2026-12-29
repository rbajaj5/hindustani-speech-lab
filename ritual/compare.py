"""Compare fixed and Bengali-trained gates on all within-recording pairs."""
import argparse
from pathlib import Path
import json
from collections import Counter
from itertools import combinations
from math import exp

from replay import SCENARIOS, SEED, TRIALS, CUT, tape, select, replay
from urdu.compare import read, summarize
from .prepare import HERE, PRIVATE, sha

ARMS = ("fixed","transfer")


def score(folder, audio, out, frozen):
    import torch
    import transformers
    from speech import save
    from .transfer import features, init
    info,tok,net = init(folder)
    source = read(frozen)
    assert source["hashes"]=={f.name:sha(f) for f in folder.glob("*.safetensors")}
    w=torch.tensor(source["weights"],dtype=torch.float64,device="cuda")
    speech=read(audio/"speech.json")
    assert speech["evidence"]==sha(audio/"manifest.json")
    manifest=read(audio/"manifest.json")["items"]
    for r,t in zip(manifest,speech.pop("rows"),strict=True):
        assert r["file"]==t["file"]
        options=[o for o in manifest if o["talk"]==r["talk"]]
        feats=features(tok,net,t["translation"],[o["option"] for o in options])
        values=(torch.tensor([f["x"] for f in feats],device="cuda",dtype=w.dtype) @ w).sigmoid().tolist()
        r.update(english=t["translation"],complete=t["token_ids"][-1]==3,ms=t["ms"],
                 candidates={o["id"]:dict(**f,value=v) for o,f,v in zip(options,feats,values,strict=True)})
        print(r["id"],r["english"],*(round(v,4) for v in (r["candidates"][r["id"]]["x"][0],
                                                           r["candidates"][r["id"]]["value"])))
    save(out/"scores.json",dict(rows=manifest,translation=speech,raw_output_sha256=sha(audio/"speech.json"),
         frozen_sha256=sha(frozen),gpu=info,torch=torch.__version__,transformers=transformers.__version__,
         peak_mib=round(torch.cuda.max_memory_allocated()/2**20,1)))


def decide(r,pair,gate,model):
    options=[r["candidates"][q["id"]] for q in pair]
    if gate=="fixed":
        return select([s for opt in options for s in opt["scores"]],r["complete"])
    winners=[]
    for i,o in enumerate(options):
        dot=sum(a*b for a,b in zip(o["x"],model["weights"],strict=True))
        assert abs(1/(1+exp(-dot))-o["value"])<1e-9
        if o["value"]>=model["cut"]:
            winners.append(i)
    return winners[0] if r["complete"] and len(winners)==1 else None


def compute(out,device,frozen):
    saved,model=read(out/"scores.json"),read(frozen)
    assert saved["frozen_sha256"]==sha(frozen)
    data=dict(scores=sha(out/"scores.json"),seeds=SEED,schedules_per_pair=TRIALS,
              cut=[CUT,model["cut"]],code={p.name:sha(p) for p in
              (HERE/"prepare.py",HERE/"cuts.json",HERE/"compare.py",HERE.parent/"replay.py")})
    for gate in ARMS:
        groups={}
        counts=Counter()
        for talk in read(HERE/"cuts.json"):
            clips=[r for r in saved["rows"] if r["talk"]==talk["name"]]
            assert len(clips)==4
            for pair in combinations(clips,2):
                name="+".join(r["id"] for r in pair)
                picks=[decide(r,pair,gate,model) for r in pair]
                versions=[(v is not None,v==k,800,800) for k,v in enumerate(picks)]
                counts.update("hold" if v is None else "match" if v==k else "wrong"
                              for k,v in enumerate(picks))
                groups[name]=dict(picks=picks,versions=versions)
        block=data[gate]=dict(pairs=groups,choices={k:counts[k] for k in ("match","wrong","hold")})
        for scene in SCENARIOS:
            rows=[tape("ritual:"+key,pair["versions"],i,scene) for key,pair in groups.items()
                  for i in range(TRIALS)]
            decisions=replay(rows,device)
            block[scene]=summarize(decisions,rows)
            del block[scene]["first_examples"]
            for j,g in enumerate(groups.values()):
                sl=slice(j*TRIALS,(j+1)*TRIALS)
                g[scene]=summarize({k:v[sl] for k,v in decisions.items()},rows[sl])
    return data


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--model",type=Path)
    ap.add_argument("--out",type=Path,default=HERE)
    ap.add_argument("--audio",type=Path,default=PRIVATE)
    ap.add_argument("--frozen",type=Path,default=HERE/"frozen.json")
    args=ap.parse_args()
    if args.model:
        from speech import save
        args.out.mkdir(exist_ok=True,parents=True)
        score(args.model,args.audio,args.out,args.frozen)
        data=compute(args.out,"cuda",args.frozen)
        save(args.out/"results.json",dict(backend="cuda",**data))
    else:
        data=compute(args.out,"cpu",args.frozen)
        assert json.loads(json.dumps(dict(backend="cuda",**data)))==read(args.out/"results.json")
        print("Matches the CUDA results.")
    for gate in ARMS:
        print(gate,data[gate]["choices"],data[gate]["routine"],data[gate]["lost_payload"]["changes"])
