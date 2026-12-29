"""Follow-up: freeze the development cutoff and source rows before scoring new audio."""
from pathlib import Path
from collections import Counter
import json
import argparse
import hashlib
import subprocess
import numpy as np
from scipy.signal import resample_poly
import torch

from . import blind, recitals, warp

HERE=Path(__file__).parent
AUDIO=HERE/"warp_audio"
# New recordings, not guaranteed new speakers. No re-fitting on this set.
ROWS={"train":[119,488,668,1502,2072,2966,4268,5137]}
STRICT=.055
RATES=(97,103,106)


def changed(x):
    # Copy 384 ms of speech around a high-energy region, without word annotations.
    length=6144
    starts=np.arange(0,len(x)-length+1,320)
    power=np.cumsum(np.r_[0.,x*x])
    start=int(starts[np.argmax(power[starts+length]-power[starts])])
    end=start+length
    yield "natural",x
    for ratio in RATES:
        copy=resample_poly(x[start:end],ratio,100)
        yield str(ratio),np.concatenate([x[:end],np.zeros(997),copy,x[end:]])


def measure(device):
    manifest=json.loads((AUDIO/"manifest.json").read_text("utf8"))
    assert [i["index"] for i in manifest["items"]]==ROWS["train"]
    records=[]
    for item in manifest["items"]:
        file=AUDIO/item["file"]
        assert recitals.digest(file)==item["sha256"] and item["source"]!="tts_aug"
        for kind,x in changed(blind.read_pcm(file)):
            r=warp.scan(x,device)
            r.pop("route")
            records.append(dict(source=str(item["index"]),kind=kind,
                        input_sha256=hashlib.sha256(x.astype("<f8").tobytes()).hexdigest(),**r))
    return records


def summarize(rows):
    groups={}
    for r in rows:
        block=groups.setdefault(r["kind"],Counter(n=0,rigid=0,first=0,strict=0))
        block["n"]+=1
        block["rigid"]+=int(r["rigid"]<=STRICT)
        block["first"]+=int(r["dtw"]<=warp.CUT)
        block["strict"]+=int(r["dtw"]<=STRICT)
    return groups


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--fetch",action="store_true")
    p.add_argument("--cuda",action="store_true")
    p.add_argument("--out",type=Path,default=HERE/"warp_check.json")
    args=p.parse_args()
    if args.fetch:
        recitals.DIRECTORY=AUDIO
        recitals.ROWS=ROWS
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
        torch.cuda.set_per_process_memory_fraction(.20)
    dev=json.loads((HERE/"warp.json").read_text("utf8"))["test"]
    assert dev["code"]==recitals.digest(HERE/"warp.py")
    rows=measure("cuda" if args.cuda else "cpu")
    obj=dict(code=recitals.digest(Path(__file__)),first_run=recitals.digest(HERE/"warp.json"),
        manifest=recitals.digest(AUDIO/"manifest.json"),cut=STRICT,
        development=summarize(dev["rows"]),follow_up=summarize(rows))
    if args.cuda:
        summary=dict(gpu=status,torch=torch.__version__,cuda=torch.version.cuda,
                     peak_allocated_bytes=torch.cuda.max_memory_allocated(),summary=obj,rows=rows)
        args.out.write_bytes((json.dumps(summary,indent=2)+"\n").encode())
        print(obj["follow_up"])
    else:
        saved=json.loads(args.out.read_text("utf8"))
        assert obj==saved["summary"]
        for new,old in zip(rows,saved["rows"],strict=True):
            assert new["input_sha256"]==old["input_sha256"]
            for k in ("dtw","rigid"):
                assert abs(new[k]-old[k])<1e-6
        print("Verified",len(rows),"follow-up scores and both thresholds.")


if __name__=="__main__":
    main()
