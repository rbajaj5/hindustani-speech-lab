"""Separate pitch-preserving sensitivity and post-score localization audit."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess

import numpy as np
import torch

from . import blind, warp, warp_check as check
from .recitals import digest


def stretch(samples, ratio):
    # Pad half a second at each edge; trim the output at scaled boundaries.
    audio=np.pad(samples,8000).astype("<f4").tobytes()
    output=subprocess.check_output(["ffmpeg","-v","error","-f","f32le","-ar","16000","-ac","1",
        "-i","-","-af",f"rubberband=tempo={100/ratio}:pitch=1","-f","f32le","-"],input=audio)
    padded=np.frombuffer(output,"<f4")
    assert len(padded)==round((len(samples)+16000)*ratio/100)
    return padded[80*ratio:-80*ratio].astype(float)


def coverage(row,start,end,length):
    # Evaluate only after scanning. A DTW path never reverses either clock.
    a=row["first"]*4
    b=(row["second"]+row["offsets"][0][1])*4
    c=(row["second"]+sum(row["offsets"][1])+1)*4
    assert c>b
    def overlap(left,right,target,n):
        return max(0,min(right,target+n)-max(left,target))/(right-left)
    return round(min(overlap(a,a+warp.LENGTH*4,start,end-start),
                     overlap(b,c,end+997,length)),5)


def run(device):
    prior=json.loads((check.HERE/"warp_check.json").read_text("utf8"))
    assert digest(check.HERE/"warp_check.py")==prior["summary"]["code"]
    assert digest(check.HERE/"warp.py")==json.loads((check.HERE/"warp.json").read_text("utf8"))["test"]["code"]
    old={(r["source"],r["kind"]):r for r in prior["rows"]}
    rows=[]
    for index in check.ROWS["train"]:
        x=blind.read_pcm(check.AUDIO/f"train_{index}.wav")
        energy=np.convolve(x*x,np.ones(6144),mode="valid")[::320]
        start=int(energy.argmax())*320
        end=start+6144
        for kind,original in check.changed(x):
            if kind=="natural":
                continue
            ref=old[str(index),kind]
            assert hashlib.sha256(original.astype("<f8").tobytes()).hexdigest()==ref["input_sha256"]
            assert np.array_equal(original[:end],x[:end]) and not original[end:end+997].any()
            y=stretch(x[start:end],int(kind))
            edited=np.r_[x[:end],np.zeros(997),y,x[end:]]
            record=warp.scan(edited,device)
            record.pop("route")
            rows.append(dict(source=str(index),kind=kind,**record,
                input_sha256=hashlib.sha256(edited.astype("<f8").tobytes()).hexdigest(),
                source_start=start,copy_samples=len(y),
                overlap=coverage(record,start,end,len(y)),
                resample_overlap=coverage(ref,start,end,len(original)-len(x)-997)))
    return rows


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--cuda",action="store_true")
    p.add_argument("--out",type=Path,default=check.HERE/"tempo.json")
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
        torch.cuda.set_per_process_memory_fraction(.20)
    rows=run("cuda" if args.cuda else "cpu")
    summary=dict(code=digest(Path(__file__)),prior=digest(check.HERE/"warp_check.json"),
                 groups=check.summarize(rows))
    if args.cuda:
        obj=dict(summary=summary,rows=rows,gpu=status,torch=torch.__version__,cuda=torch.version.cuda,
                 peak_allocated_bytes=torch.cuda.max_memory_allocated(),
                 ffmpeg=subprocess.check_output(["ffmpeg","-version"],text=True).splitlines()[0])
        args.out.write_bytes((json.dumps(obj,indent=2)+"\n").encode())
        print(summary["groups"])
        for r in rows:
            if r["dtw"]<=check.STRICT:
                print(r["source"],r["kind"],r["overlap"])
    else:
        obj=json.loads(args.out.read_text("utf8"))
        assert summary==obj["summary"]
        for new,old in zip(rows,obj["rows"],strict=True):
            for key in ("dtw","rigid"):
                assert abs(new.pop(key)-old.pop(key))<1e-6
            assert new==old
        print("Verified",len(rows),"tempo controls and localization scores.")


if __name__=="__main__":
    main()
