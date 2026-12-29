"""Offline copy screen: identical shortlists, rigid lag versus banded subsequence DTW."""
import argparse
from collections import Counter
from pathlib import Path
import hashlib
import json
import subprocess
import time

import numpy as np
import torch
from scipy.signal import resample_poly

from . import blind

HERE = Path(__file__).parent
BASELINE = HERE / "blind.json"
RATE = 4000
STEP, LENGTH, BAND = 32, 768, 64
FIRST, LAST = 28, 185
TOP = 96
PENALTY = .02
CUT = .08
CONFIG = dict(rate=RATE, step=STEP, length=LENGTH, band=BAND, lag_steps=[FIRST,LAST],
              candidates=TOP, penalty=PENALTY, threshold=CUT, min_rms=blind.MIN_RMS)


def shortlist(x):
    """Find the strongest later spectral match per anchor without knowing word cuts."""
    frames = x.unfold(0, STEP*2, STEP)
    power = torch.fft.rfft(frames * torch.hann_window(2*STEP, device=x.device,
                            dtype=x.dtype)).abs()
    logspec = (power + 1e-4).log()
    logspec -= logspec.mean(0)
    # All 23 spectra per 192 ms window, with no future-frame padding.
    feature = logspec.unfold(0, LENGTH//STEP-1, 1).flatten(1)
    feature = torch.nn.functional.normalize(feature,dim=1)
    energy = x.unfold(0,LENGTH,STEP).std(1,correction=0)
    indices = torch.arange(len(feature),device=x.device)
    good = energy >= blind.MIN_RMS
    lag = indices[None,:]-indices[:,None]
    valid = (lag>=FIRST) & (lag<=LAST) & good[:,None] & good[None,:]
    valid &= ((indices*STEP+LENGTH+BAND)<=len(x))[None,:]
    scores, second = (feature @ feature.T).masked_fill_(~valid,-torch.inf).max(1)
    first = scores.argsort(descending=True,stable=True)[:TOP]
    first = first[scores[first].isfinite()]
    return torch.stack((first,second[first]),1)*STEP


def costs(x, pairs):
    windows = x.unfold(0,LENGTH,1)
    ref = windows[pairs[:,0]]
    compare = x.unfold(0,LENGTH+2*BAND,1)[pairs[:,1]-BAND]
    mid = compare[:,BAND:BAND+LENGTH]
    def normalized(a,center):
        return (a-center.mean(1,keepdim=True))/center.std(1,correction=0,keepdim=True).clamp_min(1e-8)
    left = normalized(ref,ref)
    right = normalized(compare,mid)
    return (left[:,:,None]-right.unfold(1,2*BAND+1,1)).square()


def solve(cost):
    """D[i,k] at lag offset k = j-i+BAND. Free start and end on the second signal."""
    rigid = cost.sum(1).min(1).values / cost.shape[1]
    # Horizontal runs can be minimized in parallel with a prefix minimum.
    prev = cost[:,0]
    pad = torch.full_like(prev[:,:1],torch.inf)
    for row in cost.transpose(0,1)[1:]:
        entry = row + torch.minimum(prev,torch.cat((prev[:,1:],pad),1)+PENALTY)
        prefix = (row+PENALTY).cumsum(1)
        prev = prefix + (entry-prefix).cummin(1).values
    return rigid, prev.min(1).values/cost.shape[1]


def path(cost):
    """Independent row-by-row backtrack of the winning alignment for audit and rendering."""
    n,w = cost.shape
    d = np.empty_like(cost)
    d[0] = cost[0]
    back = np.zeros((n,w),dtype=np.int8)
    for i in range(1,n):
        for k in range(w):
            a = d[i-1,k]
            b = d[i-1,k+1]+PENALTY if k+1<w else np.inf
            c = d[i,k-1]+PENALTY if k else np.inf
            best = min(a,b,c)
            back[i,k] = 0 if best==a else 1 if best==b else 2
            d[i,k] = cost[i,k]+best
    i,k = n-1,int(d[-1].argmin())
    loss = d[i,k]/n
    route = []
    while True:
        route.append((i,k-w//2))
        if i==0:
            return loss,route[::-1]
        move = back[i,k]
        i -= int(move!=2)
        k += (1 if move==1 else -1 if move==2 else 0)


@torch.inference_mode()
def scan(signal,device):
    if signal.ndim!=1 or not np.isfinite(signal).all():
        raise ValueError("Expected finite mono PCM")
    x = torch.as_tensor(resample_poly(signal,1,4),device=device,dtype=torch.float64)
    if len(x)<LENGTH+FIRST*STEP+BAND:
        return None
    pairs = shortlist(x)
    if not len(pairs):
        return None
    cost = costs(x,pairs)
    rigid,warped = solve(cost)
    assert warped.device.type==device and torch.all(warped<=rigid+1e-8)
    best = int(warped.argmin())
    check,route = path(cost[best].cpu().numpy())
    assert abs(check-warped[best].item())<1e-8
    a,b = pairs[best].tolist()
    return dict(rigid=round(rigid.min().item(),8),dtw=round(float(check),8),
                candidates=len(pairs),first=a,second=b,offsets=[list(route[0]),list(route[-1])],
                route=route)


def run(device,extra=None):
    baseline = json.loads(BASELINE.read_text("utf8"))["test"]
    assert baseline["code"]==blind.digest(HERE/"blind.py")
    refs = {(r["kind"],r["source"]):r for r in baseline["rows"]}
    totals = {}
    rows = []
    for kind,source,x in blind.trials(blind.inputs(extra)):
        ref = refs[kind,source]
        h = hashlib.sha256(x.astype("<f8").tobytes()).hexdigest()
        assert h==ref["input_sha256"]
        found = scan(x,device)
        if found is None:
            raise ValueError("No candidate in study recording")
        route = found.pop("route")
        actions = {"baseline":ref["action"]}
        for method in ("rigid","dtw"):
            actions[method] = "review" if found[method]<=CUT else "pass"
        group = totals.setdefault(kind,Counter(n=0,baseline=0,rigid=0,dtw=0))
        group["n"]+=1
        for k,v in actions.items():
            group[k]+=int(v=="review")
        row = dict(kind=kind,source=source,input_sha256=h,**found,actions=actions)
        if kind=="stretch_retry":
            # AFTER scoring: check whether the selected match really spans the edit.
            idx = int(source)
            ms,dur = blind.TOKENS[idx] if idx in blind.TOKENS else blind.REPETITIONS[idx][1:]
            start,end = ms*4,(ms+dur)*4
            retry = end+blind.GAP/4
            left,right = found["first"],found["second"]
            inside=sum(start<=left+i<end and retry<=right+i+offset<retry+dur*4*1.03
                       for i,offset in route)
            row["inside_fraction"]=round(inside/len(route),5)
            if source=="662":
                row["path"]=route
        rows.append(row)
        print(kind,source,found["rigid"],found["dtw"],row.get("inside_fraction",""),flush=True)
    return dict(config=CONFIG,code=blind.digest(Path(__file__)),baseline=blind.digest(BASELINE),
                reviews=totals,rows=rows)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--cuda",action="store_true")
    p.add_argument("--out",type=Path,default=HERE/"warp.json")
    p.add_argument("--extra",type=Path)
    args = p.parse_args()
    torch.set_num_threads(3)
    if not __debug__:
        raise RuntimeError("Do not disable assertions")
    if args.cuda:
        if args.out.exists():
            raise FileExistsError(args.out)
        status = subprocess.check_output(["nvidia-smi","--query-gpu=name,memory.used,utilization.gpu",
                                         "--format=csv,noheader,nounits"],text=True).strip()
        if len(status.splitlines())!=1 or int(status.split(",")[-2])>1200 or int(status.split(",")[-1])>15:
            raise RuntimeError("GPU busy; defer")
        torch.cuda.set_per_process_memory_fraction(.20)
        start = time.perf_counter()
        data = run("cuda",args.extra)
        torch.cuda.synchronize()
        meta = dict(gpu=status,torch=torch.__version__,cuda=torch.version.cuda,
                    peak_allocated_bytes=torch.cuda.max_memory_allocated(),test=data,
                    wall_seconds=round(time.perf_counter()-start,2))
        args.out.write_bytes((json.dumps(meta,indent=2)+"\n").encode())
        print(data["reviews"],flush=True)
    else:
        old = json.loads(args.out.read_text("utf8"))["test"]
        data = run("cpu",args.extra)
        for key in ("config","code","baseline"):
            assert old[key]==data[key]
        saved = {(r["kind"],r["source"]):r for r in old["rows"]}
        for row in data["rows"]:
            ref = saved[row["kind"],row["source"]]
            for k in ("input_sha256","actions"):
                assert row[k]==ref[k]
            for k in ("dtw","rigid"):
                assert abs(row[k]-ref[k])<1e-6
        print("Verified",len(data["rows"]),"of",len(saved),"DTW and rigid scores and actions.")


if __name__=="__main__":
    main()
