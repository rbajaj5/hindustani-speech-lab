"""Blind, offline waveform screening. No transcript, IDs, clip cuts or packet boundaries in scan()."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import subprocess
import wave

import numpy as np
from scipy.signal import resample_poly

from .recitals import DIRECTORY, digest

HERE = Path(__file__).parent
RATE = 16000
WINDOW, HOP = 2560, 1280
MIN_LAG, MAX_LAG = 3200, 24000
MIN_RMS, CUT = .005, .995
# These cuts create test stimuli only. They never enter scan().
REPETITIONS = {
    1079: ("तत्र तत्र", 570, 365),
    1619: ("पुनः पुनः", 4290, 340),
    1839: ("पदे पदे", 9930, 540),
    1861: ("यं यम्", 356, 320),
    3296: ("तत्र तत्र", 7750, 280),
    4023: ("तत्र तत्र", 2630, 280),
    5109: ("पुनः पुनः", 4230, 390),
    273: ("यदा यदा", 418, 420),
}
TOKENS = {662:(3145,580), 5486:(9090,1050), 701:(14420,1020)}
EXTRA = {
    5486: ("test","edf78dd29abec2e1ecfc75520b13b5478c909387fbfb6ff9701c83d5ea756595"),
    701: ("validation","d0ec7bddffd40854ff7e85bdcea3b74853a40b6955d1492d23039ca3c9ffeab4"),
}
SEED = 281226
GAP = 1381  # samples, deliberately not frame-aligned


def read_pcm(path):
    with wave.open(str(path)) as f:
        assert f.getframerate()==RATE and f.getsampwidth()==2
        samples=np.frombuffer(f.readframes(f.getnframes()),"<i2").reshape(-1,f.getnchannels())
    return samples.mean(axis=1)/32768


def inputs(extra=None):
    manifest=json.loads((DIRECTORY/"manifest.json").read_text("utf8"))
    recordings={}
    for item in manifest["items"]:
        idx=item["index"]
        if idx in REPETITIONS or idx==662:
            p=DIRECTORY/item["file"]
            assert digest(p)==item["sha256"]
            recordings[idx]=read_pcm(p)
    if extra:
        for idx,(_,expected) in EXTRA.items():
            p=extra/f"inspect{idx}.wav"
            assert digest(p)==expected
            recordings[idx]=read_pcm(p)
    return recordings


def scan(signal,device):
    """Search a 1-D clip for a later close copy using normalized cross-correlation."""
    import torch
    if signal.ndim!=1 or not np.isfinite(signal).all():
        raise ValueError("Expected finite mono PCM")
    x=torch.as_tensor(signal,dtype=torch.float64,device=device)
    if x.numel()<WINDOW+MIN_LAG:
        return 0.,None,None
    # Fixed template grid; all candidate sample lags, including off-grid copies.
    length=WINDOW+MAX_LAG
    nfft=1<<(length-1).bit_length()
    starts=torch.arange(0,len(x)-WINDOW-MIN_LAG+1,HOP,device=device)
    frames=torch.nn.functional.pad(x,(0,MAX_LAG)).unfold(0,length,HOP)[:len(starts)]
    anchor=frames[:,:WINDOW]
    centered=anchor-anchor.mean(dim=1,keepdim=True)
    power=centered.square().sum(1,keepdim=True)
    dots=torch.fft.irfft(torch.fft.rfft(frames,n=nfft)*torch.fft.rfft(centered,n=nfft).conj(),
                          n=nfft)[:,MIN_LAG:MAX_LAG+1]
    def rolling(t):
        cs=torch.nn.functional.pad(t.cumsum(0),(1,0))
        return cs[WINDOW:]-cs[:-WINDOW]
    power2=(rolling(x.square())-rolling(x).square()/WINDOW).clamp_min_(0)
    energies=torch.nn.functional.pad(power2,(0,MAX_LAG)).unfold(0,MAX_LAG+1,HOP)[:len(starts),MIN_LAG:]
    valid=(power>=MIN_RMS**2*WINDOW) & (energies>=MIN_RMS**2*WINDOW)
    corr=(dots/(power*energies).clamp_min(1e-20).sqrt()).masked_fill_(~valid,-1)
    if corr.device.type!=device:
        raise RuntimeError("wrong compute device")
    best,idx=corr.flatten().max(0)
    if best.item()<=0:
        return 0.,None,None
    at,off=divmod(idx.item(),corr.shape[1])
    return min(1.,best.item()),at*HOP,at*HOP+MIN_LAG+off


def trials(sources):
    rng=np.random.default_rng(SEED)
    tokens={}
    for idx,(ms,dur) in TOKENS.items():
        if idx in sources:
            tokens[idx]=sources[idx][16*ms:16*(ms+dur)]
    for idx,x in sources.items():
        if idx in REPETITIONS:
            _,ms,dur=REPETITIONS[idx]
            yield "natural_repeat",str(idx),x
        else:
            ms,dur=TOKENS[idx]
            yield "single_original",str(idx),x
        end=(ms+dur)*16
        part=x[ms*16:end]
        assert len(part)==dur*16
        def insert(segment):
            return np.concatenate([x[:end],np.zeros(GAP),segment,x[end:]])
        gain=.75*part
        noise=rng.standard_normal(len(gain))*np.sqrt(np.mean(gain**2))/10**(30/20)
        yield "exact_retry",str(idx),insert(part)
        yield "gain_noise_retry",str(idx),insert(gain+noise)
        yield "stretch_retry",str(idx),insert(resample_poly(part,103,100))
        if idx in tokens:
            # Deliberate editorial reuse and network replay have identical evidence.
            yield "intentional_copy",str(idx),insert(part)
            for other,token in tokens.items():
                if other!=idx:
                    yield "edited_distinct",f"{idx}+{other}",insert(token)


def run(device,extra=None):
    import torch
    rows=[]
    counts={}
    for kind,name,x in trials(inputs(extra)):
        score,a,b=scan(x,device)
        if a is not None:
            # Verify the GPU peak directly at its two selected windows.
            cpu=np.corrcoef(x[a:a+WINDOW],x[b:b+WINDOW])[0,1]
            assert abs(score-cpu)<1e-7
        action="review" if score>=CUT else "pass"
        counts.setdefault(kind,Counter({"pass":0,"review":0}))[action]+=1
        rows.append(dict(kind=kind,source=name,seconds=len(x)/RATE,
            input_sha256=hashlib.sha256(x.astype("<f8").tobytes()).hexdigest(),
            peak=round(score,8),match_samples=[a,b],action=action))
    return dict(code=digest(Path(__file__)),manifest=digest(DIRECTORY/"manifest.json"),
        settings=dict(rate=RATE,window=WINDOW,hop=HOP,lag=[MIN_LAG,MAX_LAG],
                      min_rms=MIN_RMS,threshold=CUT,seed=SEED,gap=GAP),
        counts=counts,rows=rows)


def main():
    import torch
    import scipy
    parser=argparse.ArgumentParser()
    parser.add_argument("--cuda",action="store_true")
    parser.add_argument("--out",type=Path,default=HERE/"blind.json")
    parser.add_argument("--extra",type=Path)
    args=parser.parse_args()
    torch.set_num_threads(3)
    if args.cuda:
        if args.out.exists():
            raise FileExistsError(args.out)
        status=subprocess.check_output(["nvidia-smi","--query-gpu=name,memory.used,utilization.gpu",
                                        "--format=csv,noheader,nounits"],text=True).strip()
        if len(status.splitlines())!=1 or int(status.split(",")[-2])>1200 or int(status.split(",")[-1])>15:
            raise RuntimeError("GPU busy; defer")
        torch.cuda.set_per_process_memory_fraction(.20)
        result=run("cuda",args.extra)
        meta=dict(gpu=status,cuda=torch.version.cuda,torch=torch.__version__,numpy=np.__version__,
                  scipy=scipy.__version__,peak_allocated_bytes=torch.cuda.max_memory_allocated(),test=result)
        args.out.write_bytes((json.dumps(meta,ensure_ascii=False,indent=2)+"\n").encode())
    else:
        result=run("cpu",args.extra)
        old=json.loads(args.out.read_text("utf8"))["test"]
        assert result["code"]==old["code"] and result["manifest"]==old["manifest"]
        by_key={(r["kind"],r["source"]):r for r in old["rows"]}
        for row in result["rows"]:
            ref=by_key[row["kind"],row["source"]]
            assert row["input_sha256"]==ref["input_sha256"]
            assert row["action"]==ref["action"] and abs(row["peak"]-ref["peak"])<1e-6
        print("Reproduced",len(result["rows"]),"of",len(old["rows"]),"decisions and peak scores.")
    print(result["counts"])


if __name__=="__main__":
    main()
