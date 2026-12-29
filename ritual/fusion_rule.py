"""A waveform check at Whisper's proposed pair, never a search for another pair."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

import numpy as np
import torch

from . import blind, embedding_check as prior, embeddings as emb, fragment, fusion, recitals, warp_check

THRESHOLD = .70
HERE = Path(__file__).parent


def decide(cost, wave, local, similarity):
    candidate = cost <= prior.CUT
    return dict(wave=wave<=warp_check.STRICT, embedding=candidate,
                both=candidate and wave<=warp_check.STRICT,
                local_dtw=candidate and local<=warp_check.STRICT,
                fused=candidate and similarity>=THRESHOLD)


def summary(rows):
    result={}
    for key in ("wave","embedding","both","local_dtw","fused"):
        flagged=[r for r in rows if r["decisions"][key]]
        edits=[r for r in flagged if r["ratio"]!=100]
        result[key]=dict(flagged=len(edits),false_alarms=len(flagged)-len(edits))
        if key in ("wave","embedding","fused"):
            label = "wave" if key=="wave" else "embedding"
            result[key]["located"]=sum(r[label+"_overlap"]>=.5 for r in edits)
    return result


def audit(x,hit,features):
    # Independent verification of the winning lags at the original PCM sample rate.
    for j,(shift,score) in enumerate(zip(features["shifts"],features["peaks"],strict=True)):
        if score==-1:
            continue
        a=hit["first"]+j*fragment.STEP
        b=hit["second"]+j*fragment.STEP+shift
        v=np.corrcoef(x[a:a+fragment.WINDOW],x[b:b+fragment.WINDOW])[0,1]
        assert abs(score-v)<1e-6


def screen(rows,signals,device):
    output=[]
    for r,x in zip(rows,signals,strict=True):
        h=hashlib.sha256(x.astype("<f8").tobytes()).hexdigest()
        assert r["input_sha256"]==h
        hit=r["embedding"]
        features=fragment.local_audio(x,hit,device)
        audit(x,hit,features)
        actions=decide(hit["cost"],r["wave"]["dtw"],r["local"]["dtw"],features["median"])
        output.append(dict(source=r["source"],ratio=r["ratio"],input_sha256=h,
            embedding=hit["cost"],wave=r["wave"]["dtw"],local=r["local"]["dtw"],
            embedding_overlap=hit.get("overlap"),wave_overlap=r["wave"].get("overlap"),
            **features,decisions=actions))
    return dict(counts=summary(output),rows=output)


def signals(folder,indices):
    for index in indices:
        x=blind.read_pcm(HERE/folder/f"train_{index}.wav")
        for _,signal,_ in prior.stimuli(x):
            yield signal


def run(device):
    data={}
    for name,folder,indices in [("replay","check_audio",prior.ROWS),("fresh","fusion_audio",fusion.NEW)]:
        inputs=json.loads((HERE/f"fusion_{name}.json").read_text("utf8"))
        assert all(recitals.digest(HERE/k)==v for k,v in inputs["provenance"].items())
        data[name]=screen(inputs["rows"],signals(folder,indices),device)
        print(name,data[name]["counts"],flush=True)
    # Revisit the earlier yuge yuge failure without treating it as a new recording.
    old=json.loads((HERE/"embeddings.json").read_text("utf8"))
    check=[]
    for r in old["rows"]:
        if r["group"]!="natural":
            continue
        x=blind.read_pcm(warp_check.AUDIO/f"train_{r['source']}.wav")
        assert hashlib.sha256(x.astype("<f8").tobytes()).hexdigest()==r["input_sha256"]
        hit=r["results"]["stem"]
        features=fragment.local_audio(x,hit,device)
        audit(x,hit,features)
        check.append(dict(source=int(r["source"]),cost=hit["cost"],median=features["median"],
                          flagged=hit["cost"]<=prior.CUT and features["median"]>=THRESHOLD))
    return dict(**data,previous_originals=check)


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--cuda",action="store_true")
    p.add_argument("--out",type=Path,default=HERE/"fusion_result.json")
    args=p.parse_args()
    if not __debug__:
        raise RuntimeError("Enable assertions")
    torch.set_num_threads(3)
    if args.cuda:
        if args.out.exists():
            raise FileExistsError(args.out)
        status=subprocess.check_output(["nvidia-smi","--query-gpu=name,memory.used,utilization.gpu",
                                        "--format=csv,noheader,nounits"],text=True).strip()
        if len(status.splitlines())!=1 or int(status.split(",")[-2])>1200 or int(status.split(",")[-1])>15:
            raise RuntimeError("GPU busy; defer")
        torch.cuda.set_per_process_memory_fraction(.2)
    data=run("cuda" if args.cuda else "cpu")
    provenance={k:recitals.digest(HERE/k) for k in ("fusion_rule.py","fragment.py","fusion_replay.json",
                "fusion_fresh.json","embeddings.json")}
    config=dict(embedding_cut=prior.CUT,minimum_median=THRESHOLD,
                window=fragment.WINDOW,step=fragment.STEP,radius=fragment.RADIUS)
    if args.cuda:
        obj=dict(provenance=provenance,config=config,gpu=status,torch=torch.__version__,
                 cuda=torch.version.cuda,peak_allocated_bytes=torch.cuda.max_memory_allocated(),**data)
        args.out.write_bytes((json.dumps(obj,indent=2)+"\n").encode())
    else:
        saved=json.loads(args.out.read_text("utf8"))
        assert saved["provenance"]==provenance and saved["config"]==config
        for name in ("replay","fresh"):
            assert data[name]["counts"]==saved[name]["counts"]
            for r,s in zip(data[name]["rows"],saved[name]["rows"],strict=True):
                assert r["decisions"]==s["decisions"] and r["input_sha256"]==s["input_sha256"]
                np.testing.assert_allclose(r["peaks"],s["peaks"],atol=1e-6)
        assert data["previous_originals"]==saved["previous_originals"]
        print("CPU verified all local correlations and fusion decisions")


if __name__=="__main__":
    main()
