"""Re-score waveform DTW at the two passages identified by speech embeddings."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import time

import numpy as np
from scipy.signal import resample_poly
import torch

from . import blind, embedding_check as prior, embeddings as emb, recitals, tempo, warp, warp_check

HERE = Path(__file__).parent
NEW = [1944, 2065, 2086, 2259, 2499, 2802, 3105, 3198]
LOCAL = dict(shift_ms=[0, 12, 24, 36, 48], lag_adjust_ms=[-10, 0, 10])
INPUTS = ["embedding_check.json", "embedding_check.py", "embeddings.py", "warp.py",
          "tempo.py", "warp_check.py", "blind.py", "fusion.py"]


@torch.inference_mode()
def confirm(x, hit, device):
    """Try 192 ms windows within the embedding hit; no access to edit metadata."""
    signal = torch.as_tensor(resample_poly(x, 1, 4), dtype=torch.float64, device=device)
    candidates = []
    for shift in LOCAL["shift_ms"]:
        a = hit["first"]//4 + 4*shift
        for adjust in LOCAL["lag_adjust_ms"]:
            b = hit["second"]//4 + 4*(shift+adjust)
            if b-a >= warp.LENGTH and b+warp.LENGTH+warp.BAND <= len(signal):
                candidates.append((a,b))
    if not candidates:
        return None
    pairs = torch.tensor(candidates, device=device)
    rms = signal.unfold(0,warp.LENGTH,1)[pairs].std(2,correction=0)
    pairs = pairs[(rms>=blind.MIN_RMS).all(1)]
    if not len(pairs):
        return None
    matrix = warp.costs(signal,pairs)
    _, losses = warp.solve(matrix)
    assert losses.device.type == device
    best = int(losses.argmin())
    loss, path = warp.path(matrix[best].cpu().numpy())
    assert abs(losses[best].item()-loss)<1e-8
    a,b = pairs[best].tolist()
    return dict(first=a,second=b,offsets=[list(path[0]),list(path[-1])],
                dtw=round(float(loss),8),candidates=len(pairs))


def scan(x, model, device):
    if x.ndim!=1 or not np.isfinite(x).all():
        raise ValueError("Expected finite mono PCM")
    if len(x)<emb.HOP*(emb.N+emb.LOW+emb.BAND):
        return None
    features = emb.scan(x,model)
    if features is None:
        return None
    hit = features["stem"]
    local = confirm(x,hit,device)
    global_best = warp.scan(x,device)
    if local is None or global_best is None:
        return None
    global_best.pop("route")
    return dict(embedding=hit, local=local, wave=global_best)


def measure(fresh, model, device):
    directory = HERE/"fusion_audio" if fresh else prior.AUDIO
    info = json.loads((directory/"manifest.json").read_text("utf8"))
    assert [r["index"] for r in info["items"]] == (NEW if fresh else prior.ROWS)
    before = json.loads((HERE/"embedding_check.json").read_text("utf8"))
    known = {r["input_sha256"]:r for r in before["rows"]}
    prev = json.loads((HERE/"embeddings.json").read_text("utf8"))
    seen = {r["input_sha256"] for r in prev["development"]+prev["rows"]}
    rows = []
    for item in info["items"]:
        file = directory/item["file"]
        assert recitals.digest(file)==item["sha256"] and item["source"]!="tts_aug"
        for ratio,x,span in prior.stimuli(blind.read_pcm(file)):
            h = hashlib.sha256(x.astype("<f8").tobytes()).hexdigest()
            assert h not in seen and (h not in known)==fresh
            seen.add(h)
            result = scan(x, model, device)
            if result is None:
                raise ValueError("No usable match; do not count as a pass")
            if not fresh:
                ref = known.pop(h)
                assert (ref["source"],ref["ratio"])==(item["index"],ratio)
                assert abs(result["wave"]["dtw"]-ref["wave"])<1e-6
                assert abs(result["embedding"]["cost"]-ref["cost"])<2e-5
            row = dict(source=item["index"],ratio=ratio,input_sha256=h,**result)
            if span:
                row["span"] = list(span)
                row["embedding"]["overlap"] = emb.overlap(result["embedding"],span)
                for k in ("local","wave"):
                    row[k]["overlap"] = tempo.coverage(result[k],*span)
            rows.append(row)
        print(item["index"],[r["local"]["dtw"] for r in rows[-4:]],flush=True)
    assert fresh or not known
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--cuda",action="store_true")
    parser.add_argument("--fresh",action="store_true")
    parser.add_argument("--out",type=Path)
    args = parser.parse_args()
    out = args.out or HERE/("fusion_fresh.json" if args.fresh else "fusion_replay.json")
    if not __debug__:
        raise RuntimeError("Enable assertions")
    torch.set_num_threads(3)
    if args.cuda:
        if out.exists():
            raise FileExistsError(out)
        status=subprocess.check_output(["nvidia-smi","--query-gpu=name,memory.used,utilization.gpu",
                                        "--format=csv,noheader,nounits"],text=True).strip()
        if len(status.splitlines())!=1 or int(status.split(",")[-2])>1200 or int(status.split(",")[-1])>15:
            raise RuntimeError("GPU busy; defer")
        torch.cuda.set_per_process_memory_fraction(.32)
        torch.backends.cudnn.allow_tf32=False
        torch.backends.cuda.matmul.allow_tf32=False
    device = "cuda" if args.cuda else "cpu"
    inputs = INPUTS + (["fusion_rule.py","fusion_audio/manifest.json"] if args.fresh else ["check_audio/manifest.json"])
    provenance = {name:recitals.digest(HERE/name) for name in inputs}
    model = emb.load_encoder(Path.home()/".cache/whisper/medium.pt",device)
    start = time.perf_counter()
    rows = measure(args.fresh,model,device)
    if args.cuda:
        torch.cuda.synchronize()
        obj=dict(provenance=provenance,local=LOCAL,weights=emb.WEIGHTS,gpu=status,
                 torch=torch.__version__,cuda=torch.version.cuda,whisper=model[0].__version__,
                 peak_allocated_bytes=torch.cuda.max_memory_allocated(),
                 seconds=round(time.perf_counter()-start,2),rows=rows)
        out.write_bytes((json.dumps(obj,indent=2)+"\n").encode())
    else:
        saved=json.loads(out.read_text("utf8"))
        assert saved["provenance"]==provenance
        for r,s in zip(rows,saved["rows"],strict=True):
            assert r["input_sha256"]==s["input_sha256"]
            for k,field in [("embedding","cost"),("wave","dtw"),("local","dtw")]:
                assert abs(r[k][field]-s[k][field])<2e-5
        print("CPU matched",len(rows),"triples of scores.")


if __name__=="__main__":
    main()
