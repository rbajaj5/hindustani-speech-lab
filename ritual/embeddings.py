"""Audio-only comparison of timing tolerance on learned and spectral frames."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import time

import numpy as np
import torch
from torch.nn import functional as F

from . import blind, tempo, warp, warp_check
from .recitals import digest

HERE = Path(__file__).parent
WEIGHTS = "345ae4da62f9b3d59415adc60127b97c714f32e89e936602e85993674d08dcb1"
HOP, N, BAND = 160, 24, 2
LOW, HIGH = 27, 146
MARGIN = 0.90
FEATURES = ("mel", "stem", "block4")
PRIMARY = "block4"
PARAMS = dict(hop=HOP, frames=N, band=BAND, lag=[LOW,HIGH], penalty=warp.PENALTY,
              margin=MARGIN, primary=PRIMARY, min_rms=blind.MIN_RMS, min_active=18)


def load_encoder(file,device):
    # The repository's coverage.py must not shadow Numba's optional dependency.
    original = sys.path[:]
    try:
        sys.path[:] = [p for p in original if Path(p).resolve()!=HERE.parent.resolve()]
        import whisper
    finally:
        sys.path[:] = original
    with file.open("rb") as f:
        if hashlib.file_digest(f,"sha256").hexdigest()!=WEIGHTS:
            raise ValueError("Expected the multilingual Whisper medium checkpoint")
    ckpt=torch.load(file,map_location="cpu",weights_only=True)
    dims=ckpt["dims"]
    enc=whisper.model.AudioEncoder(dims["n_mels"],dims["n_audio_ctx"],dims["n_audio_state"],
                                   dims["n_audio_head"],4)
    needed=enc.state_dict()
    enc.load_state_dict({k:ckpt["model_state_dict"]["encoder."+k] for k in needed})
    return whisper,enc.eval().to(device)


def features(x,whisper,encoder):
    # Interleave both stride-two phases. No decoder or transcript is used.
    length=len(x)//HOP
    if length>2998:
        raise ValueError("Expected short utterances")
    mel=whisper.log_mel_spectrogram(whisper.pad_or_trim(x))
    pair=torch.stack((mel,F.pad(mel[:,1:],(0,1),value=mel.min().item())))
    a=F.gelu(encoder.conv2(F.gelu(encoder.conv1(pair)))).transpose(1,2)
    def interleave(z):
        return z.transpose(0,1).flatten(0,1)[:length]
    stem=interleave(a)
    z=a+encoder.positional_embedding
    for layer in encoder.blocks:
        z=layer(z)
    return dict(mel=mel.T[:length],stem=stem,block4=interleave(z))


def pair_indices(x):
    if len(x)<HOP*(N+LOW+BAND):
        return None
    power=x.unfold(0,HOP,HOP).std(1,correction=0)
    valid=(power>=blind.MIN_RMS).unfold(0,N,1).sum(1)>=PARAMS["min_active"]
    i=torch.arange(len(valid),device=x.device)[:,None]
    j=i+torch.arange(LOW,HIGH+1,device=x.device)
    left,lag=torch.where(valid[:,None] & (j+BAND<len(valid)) & valid[j.clamp_max(len(valid)-1)])
    if not len(left):
        return None
    return torch.stack([left,left+lag+LOW],1)


def search(z,pairs):
    z=F.normalize(z-z.mean(0),dim=1)
    distances=(1-z@z.T).clamp_min_(0)
    ref=torch.arange(N,device=z.device)
    offset=torch.arange(-BAND,BAND+1,device=z.device)
    def cost(p):
        i=p[:,0,None]+ref
        j=p[:,1,None]+ref
        return distances[i[:,:,None],j[:,:,None]+offset].double()
    rigid,dtw=torch.cat([torch.stack(warp.solve(cost(p)),1) for p in pairs.split(16384)]).T
    winner=int(dtw.argmin())
    loss,path=warp.path(cost(pairs[winner:winner+1])[0].cpu().numpy())
    assert abs(loss-dtw[winner].item())<1e-8 and dtw.device==z.device
    a,b=pairs[winner].tolist()
    return dict(cost=round(float(loss),8),fixed=round(float(rigid.min()),8),
                first=a*HOP,second=(b+path[0][1])*HOP,
                stop=(b+path[-1][1]+N)*HOP,
                path=[k for _,k in path],steps=len(path))


@torch.inference_mode()
def scan(signal,model):
    if signal.ndim!=1 or not np.isfinite(signal).all():
        raise ValueError("Expected finite mono PCM")
    whisper,encoder=model
    x=torch.as_tensor(signal,dtype=torch.float32,device=encoder.conv1.weight.device)
    pairs=pair_indices(x)
    if pairs is None:
        return None
    return {k:search(z,pairs) for k,z in features(x,whisper,encoder).items()}


def test_inputs():
    # Regenerate, do not reselect, the published pitch and resampling conditions.
    ref=json.loads((HERE/"warp_check.json").read_text("utf8"))
    original={(r["source"],r["kind"]):r for r in ref["rows"]}
    data=json.loads((HERE/"tempo.json").read_text("utf8"))
    assert data["summary"]["prior"]==digest(HERE/"warp_check.json")
    edits={(r["source"],r["kind"]):r for r in data["rows"]}
    for idx in warp_check.ROWS["train"]:
        x=blind.read_pcm(warp_check.AUDIO/f"train_{idx}.wav")
        for k,r in warp_check.changed(x):
            prior=original[str(idx),k]
            if k=="natural":
                yield "natural",prior,r,None
                continue
            edit=edits[str(idx),k]
            start=edit["source_start"]
            end=start+6144
            y=tempo.stretch(x[start:end],int(k))
            pitch=np.r_[x[:end],np.zeros(997),y,x[end:]]
            yield "pitch",edit,pitch,(start,end,len(y))
            yield "resample",prior,r,(start,end,len(r)-len(x)-997)


def overlap(result,span):
    a,b,n=span
    def fraction(left,right,begin,end):
        return max(0,min(right,end)-max(left,begin))/(right-left)
    return round(min(fraction(result["first"],result["first"]+N*HOP,a,b),
                     fraction(result["second"],result["stop"],b+997,b+997+n)),5)


def score(x,ref,model,span=None):
    h=hashlib.sha256(x.astype("<f8").tobytes()).hexdigest()
    assert h==ref["input_sha256"]
    outputs=scan(x,model)
    if span is not None:
        for r in outputs.values():
            r["overlap"]=overlap(r,span)
    return dict(source=ref["source"],ratio=ref["kind"],input_sha256=h,
                wave=ref["dtw"],results=outputs)


def calibration(rows):
    return {m:round(MARGIN*min(r["results"][m]["cost"] for r in rows
              if r["ratio"] in ("natural_repeat","single_original")),8) for m in FEATURES}


def summarize(rows,cuts):
    summary={}
    for group in ("natural","pitch","resample"):
        items=[r for r in rows if r["group"]==group]
        counts=dict(n=len(items),wave=sum(r["wave"]<=warp_check.STRICT for r in items))
        for m in FEATURES:
            selected=[r["results"][m] for r in items if r["results"][m]["cost"]<=cuts[m]]
            counts[m]=len(selected)
            counts[m+"_fixed"]=sum(r["results"][m]["fixed"]<=cuts[m] for r in items)
            if group!="natural":
                counts[m+"_localized"]=sum(r["overlap"]>=.5 for r in selected)
        summary[group]=counts
    return summary


def experiment(model):
    old=json.loads((HERE/"warp.json").read_text("utf8"))["test"]
    assert old["code"]==digest(HERE/"warp.py")
    lookup={(r["source"],r["kind"]):r for r in old["rows"]}
    dev=[]
    for kind,source,x in blind.trials(blind.inputs()):
        dev.append(score(x,lookup[source,kind],model))
    cuts=calibration(dev)
    print("Cutoffs from development only",cuts,flush=True)
    cases=[]
    for group,ref,x,span in test_inputs():
        cases.append(dict(group=group,**score(x,ref,model,span)))
    return dict(development=dev,cuts=cuts,rows=cases,counts=summarize(cases,cuts))


def verify(data,saved):
    assert data["counts"]==saved["counts"]
    for m in FEATURES:
        assert abs(data["cuts"][m]-saved["cuts"][m])<2e-5
    for key in ("development","rows"):
        for a,b in zip(data[key],saved[key],strict=True):
            assert a["input_sha256"]==b["input_sha256"]
            for m in FEATURES:
                for k in ("cost","fixed"):
                    u,v=a["results"][m][k],b["results"][m][k]
                    assert abs(u-v)<2e-5,(a["source"],k,u,v)
                    assert (u<=data["cuts"][m])==(v<=saved["cuts"][m])


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--cuda",action="store_true")
    parser.add_argument("--weights",type=Path,default=Path.home()/".cache/whisper/medium.pt")
    parser.add_argument("--out",type=Path,default=HERE/"embeddings.json")
    args=parser.parse_args()
    if not __debug__:
        raise RuntimeError("Enable assertions")
    torch.set_num_threads(3)
    device="cuda" if args.cuda else "cpu"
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
    model=load_encoder(args.weights,device)
    start=time.perf_counter()
    data=experiment(model)
    print(data["counts"],flush=True)
    meta=dict(params=PARAMS,weights=WEIGHTS,hashes={name:digest(HERE/name) for name in
              ("embeddings.py","tempo.py","warp.py","warp_check.py","warp.json","tempo.json","warp_check.json")})
    if args.cuda:
        torch.cuda.synchronize()
        obj=dict(metadata=meta,gpu=status,torch=torch.__version__,cuda=torch.version.cuda,
                 whisper=model[0].__version__,peak_allocated_bytes=torch.cuda.max_memory_allocated(),
                 seconds=round(time.perf_counter()-start,2),**data)
        args.out.write_bytes((json.dumps(obj,indent=2)+"\n").encode())
    else:
        saved=json.loads(args.out.read_text("utf8"))
        assert saved["metadata"]==meta
        verify(data,saved)
        print("CPU matched CUDA scores and decisions for",len(data["rows"])+len(data["development"]),"conditions")


if __name__=="__main__":
    main()
