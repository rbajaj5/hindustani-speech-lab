"""Two deliveries of the same sound: preserve source occurrences, not transport attempts.

A distinct, bounded packet-level extension. Each batch concerns one immutable
utterance revision. The receiver gets two delivery slots, never a source count.
"""
import argparse
import hashlib
import json
import random
import statistics
import subprocess
import wave
from collections import Counter
from pathlib import Path

from replay import SEED, NEVER, TRIALS
from .token import SAMPLE, WORD

HERE = Path(__file__).parent
LINE = "दीपप्रभा यथा तस्मिन् विनश्यति विनश्यति ।"
LIMIT = 1200
N = 4 * TRIALS
PROFILES = ("intact", "delayed", "stripped", "retry_renumbered", "collision")
ARMS = ("play_all", "content", "immediate", "deadline", "queue")
LABELS = ("hold", "exact", "omission", "extra")
GAP = 240
# Each input row is two (payload arrival ms, position available ms, source
# position, vocabulary ID) records. No gold label or profile enters a policy.


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def tapes():
    assert LINE.split()[3:5] == [WORD, WORD]
    rng = random.Random(SEED)
    for _ in range(N):
        yield [(rng.randint(20,600),rng.randint(0,950),rng.random()) for _ in range(2)]


def batch(tape,profile,source):
    rows = []
    for draw in tape:
        positions = {"retry_renumbered": (4,5), "collision": (4,4)}.get(profile,source)
        packets = []
        for (at,lag,u),p in zip(draw,positions,strict=True):
            header = at
            if profile=="delayed":
                header = NEVER if u<.05 else at+lag
            if profile=="stripped":
                header = NEVER
            packets.append((at,header,p if header!=NEVER else 0,1))
        rows.append(sorted(packets,key=lambda item:item[0]))
    return rows


def positions(row,cutoff):
    unique = {}
    for slot,(_,header,position,word) in enumerate(row,1):
        if header>cutoff or position<=0 or (position in unique and unique[position][1]!=word):
            return 0
        unique.setdefault(position,(slot,word))
    return int("".join(str(unique[p][0]) for p in sorted(unique)))


def scalar(row):
    # Return playback mask in source order (1, 2, 12, 21), plus decision time.
    ready = max(e[0] for e in row)
    if ready>LIMIT:
        return {k:(0,LIMIT) for k in ARMS}
    picks = {"play_all": (12,ready), "content": (1 if row[0][3]==row[1][3] else 12,ready)}
    when = min(LIMIT,max(ready,*(e[1] for e in row)))
    for name,ms in (("immediate",ready),("deadline",LIMIT),("queue",when)):
        picks[name] = (positions(row,ms),ms)
    return picks


def cuda(rows):
    import torch
    pairs = torch.tensor(rows,dtype=torch.int64,device="cuda")
    at,header,pos,token = pairs.unbind(dim=2)
    ready = at.amax(dim=1)
    when = torch.maximum(ready,header.amax(dim=1))
    equal = pos[:,0]==pos[:,1]
    duplicate = token[:,0]==token[:,1]
    unsafe = (when>LIMIT) | (pos<=0).any(dim=1) | (equal & ~duplicate)
    ordered = torch.where(pos[:,0] <= pos[:,1],12,21)
    selected = torch.where(unsafe,0,torch.where(equal,1,ordered))
    masks = [torch.where(ready>LIMIT,0,12),
             torch.where(ready>LIMIT,0,torch.where(duplicate,1,12)),
             torch.where(when>ready,0,selected),selected,selected]
    clocks = (ready,ready,ready,torch.full_like(ready,LIMIT),when)
    out = torch.stack([torch.stack((m,t.clamp(max=LIMIT)),dim=1)
                       for m,t in zip(masks,clocks,strict=True)],dim=1)
    assert out.is_cuda
    return [dict(zip(ARMS,map(tuple,record),strict=True)) for record in out.tolist()]


def stats(rows,decisions,gold):
    out = {}
    for k in ARMS:
        counts = Counter()
        waits = []
        for packets,pick in zip(rows,decisions,strict=True):
            mask,ms = pick[k]
            n = len(str(mask)) if mask else 0
            label = "hold" if not n else "exact" if n==gold else "omission" if n<gold else "extra"
            counts[label]+=1
            waits.append(ms-max(p[0] for p in packets))
        out[k] = {s:counts[s] for s in LABELS} | dict(
            mean_extra_wait_ms=round(statistics.mean(waits),2),
            p95_extra_wait_ms=sorted(waits)[(len(waits)*95+99)//100-1])
    return out


def playback(mask,device):
    """Compose the observed queue's PCM output from the slots it released."""
    import torch
    with wave.open(str(SAMPLE)) as f:
        assert f.getparams()[:3]==(1,2,24000)
        pcm = torch.frombuffer(bytearray(f.readframes(f.getnframes())),dtype=torch.int16)
    delivered = torch.stack((pcm,pcm)).to(device)
    assert torch.equal(delivered[0],delivered[1])
    gap = torch.zeros(GAP*24,dtype=pcm.dtype,device=device)
    parts = []
    for ch in str(mask) if mask else "":
        if parts:
            parts.append(gap)
        parts.append(delivered[int(ch)-1])
    return torch.cat(parts).cpu().numpy().tobytes() if parts else b""


def run(device):
    schedule = list(tapes())
    saved = {}
    for profile in PROFILES:
        block = {}
        for name,source in [("verse",(4,5)),("retry",(4,4))]:
            rows = batch(schedule,profile,source)
            reference = [scalar(row) for row in rows]
            result = cuda(rows) if device=="cuda" else reference
            if result!=reference:
                raise ValueError(f"GPU mismatch: {profile}/{name}")
            mask = result[0]["queue"][0]
            audio = playback(mask,device)
            block[name] = dict(counts=stats(rows,result,len(set(source))),
                example=dict(arrivals=rows[0], decisions=result[0],
                             pcm_sha256=hashlib.sha256(audio).hexdigest(),samples=len(audio)//2),
                trace_sha256=hashlib.sha256(json.dumps([rows,result],sort_keys=True).encode()).hexdigest())
        saved[profile]=block
    return dict(line=LINE,word=WORD,seed=SEED,per_history=N,deadline_ms=LIMIT,
                sha256={p.name:digest(p) for p in (Path(__file__),SAMPLE,HERE/"token.py",HERE.parent/"replay.py")},
                profiles=saved)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--cuda",action="store_true")
    parser.add_argument("--out",type=Path,default=HERE/"repeat.json")
    args=parser.parse_args()
    if not args.cuda:
        expected=json.loads(args.out.read_text("utf8"))["test"]
        if json.loads(json.dumps(run("cpu")))!=expected:
            raise ValueError("Mismatch against published CUDA traces")
        print("All scalar decisions, waits, audio outputs and trace hashes reproduced.")
        return
    import torch
    if args.out.exists():
        raise FileExistsError(args.out)
    gpu=subprocess.check_output(["nvidia-smi","--query-gpu=name,memory.used,utilization.gpu",
                                 "--format=csv,noheader,nounits"],text=True).strip()
    if len(gpu.splitlines())!=1 or int(gpu.split(",")[-2])>1200 or int(gpu.split(",")[-1])>15:
        raise RuntimeError("GPU busy; defer")
    torch.cuda.set_per_process_memory_fraction(.20)
    data=run("cuda")
    checked=N*len(PROFILES)*2*len(ARMS)
    obj=dict(gpu=gpu,torch=torch.__version__,cuda=torch.version.cuda,
             peak_bytes=torch.cuda.max_memory_allocated(),scalar_checks=checked,test=data)
    args.out.write_bytes((json.dumps(obj,ensure_ascii=False,indent=2)+"\n").encode())
    print(gpu, checked, "policy decisions verified")
    for k,v in data["profiles"].items():
        print(k,v["verse"]["counts"]["queue"],v["retry"]["counts"]["queue"])


if __name__=="__main__":
    main()
