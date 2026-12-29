"""Fresh pitch-preserving edits, with a cutoff chosen on the prior comparison only."""
import argparse
import hashlib
import json
import subprocess
import time
from pathlib import Path

import numpy as np
import torch

from . import blind, embeddings as emb, recitals, tempo, warp, warp_check

AUDIO = emb.HERE/"check_audio"
ROWS = [63,79,895,1015,1573,1662,1714,1925]
CUT = .05


def summarize(rows):
    summary={}
    for group in ("natural","pitch"):
        records=[r for r in rows if r["group"]==group]
        counts={"n":len(records)}
        for metric,cut in (("wave",warp_check.STRICT),("fixed",CUT),("cost",CUT)):
            chosen=[r for r in records if r[metric]<=cut]
            counts[metric]=len(chosen)
            if group=="pitch" and metric!="fixed":
                counts[metric+"_located"]=sum(r[metric+"_overlap"]>=.5 for r in chosen)
        summary[group]=counts
    return summary


def stimuli(x):
    length=6144
    positions=np.arange(0,len(x)-length+1,320)
    energy=np.cumsum(np.r_[0.,x*x])
    a=int(positions[np.argmax(energy[positions+length]-energy[positions])])
    b=a+length
    yield 100,x,None
    for ratio in warp_check.RATES:
        y=tempo.stretch(x[a:b],ratio)
        yield ratio,np.r_[x[:b],np.zeros(997),y,x[b:]],(a,b,len(y))


@torch.inference_mode()
def measure(device,model):
    meta=json.loads((AUDIO/"manifest.json").read_text("utf8"))
    assert [r["index"] for r in meta["items"]]==ROWS
    old=json.loads((emb.HERE/"embeddings.json").read_text("utf8"))
    seen={r["input_sha256"] for r in old["rows"]+old["development"]}
    rows=[]
    for item in meta["items"]:
        file=AUDIO/item["file"]
        assert recitals.digest(file)==item["sha256"] and item["source"]!="tts_aug"
        for ratio,x,span in stimuli(blind.read_pcm(file)):
            h=hashlib.sha256(x.astype("<f8").tobytes()).hexdigest()
            assert h not in seen
            seen.add(h)
            # Both scans receive the whole waveform, never source positions.
            raw=warp.scan(x,device)
            result=emb.scan(x,model)["stem"]
            row=dict(source=item["index"],ratio=ratio,input_sha256=h,
                     group="pitch" if span else "natural",wave=raw["dtw"],**result)
            if span:
                row["cost_overlap"]=emb.overlap(result,span)
                row["wave_overlap"]=tempo.coverage(raw,*span)
            rows.append(row)
        print(item["index"],flush=True)
    return rows


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--fetch",action="store_true")
    p.add_argument("--cuda",action="store_true")
    p.add_argument("--out",type=Path,default=emb.HERE/"embedding_check.json")
    args=p.parse_args()
    if args.fetch:
        recitals.DIRECTORY=AUDIO
        recitals.ROWS={"train":ROWS}
        recitals.fetch()
        return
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
        torch.cuda.set_per_process_memory_fraction(.32)
        torch.backends.cudnn.allow_tf32=False
        torch.backends.cuda.matmul.allow_tf32=False
    device="cuda" if args.cuda else "cpu"
    model=emb.load_encoder(Path.home()/".cache/whisper/medium.pt",device)
    start=time.perf_counter()
    rows=measure(device,model)
    summary=dict(counts=summarize(rows),cut=CUT,
                 manifest=recitals.digest(AUDIO/"manifest.json"),
                 code=recitals.digest(Path(__file__)),
                 prior=recitals.digest(emb.HERE/"embeddings.json"))
    print(summary["counts"],flush=True)
    if args.cuda:
        torch.cuda.synchronize()
        obj=dict(summary=summary,gpu=status,torch=torch.__version__,cuda=torch.version.cuda,
                 peak_allocated_bytes=torch.cuda.max_memory_allocated(),
                 seconds=round(time.perf_counter()-start,2),rows=rows)
        args.out.write_bytes((json.dumps(obj,indent=2)+"\n").encode())
    else:
        stored=json.loads(args.out.read_text("utf8"))
        assert summary==stored["summary"]
        for new,old in zip(rows,stored["rows"],strict=True):
            assert new["input_sha256"]==old["input_sha256"]
            for k in ("cost","fixed","wave"):
                assert abs(new[k]-old[k])<2e-5
        print("Verified",len(rows),"comparisons")


if __name__=="__main__":
    main()
