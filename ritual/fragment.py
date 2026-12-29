"""Local waveform agreement at the embedding hit. No transcripts or known copy timing."""
import numpy as np
import torch
from . import blind, embeddings as emb
from . import embedding_check as prior

import hashlib
import json

# 16 kHz throughout. Within each embedding hit take seven 60 ms pieces.
WINDOW=960
STEP=480
RADIUS=320


@torch.inference_mode()
def local_audio(signal,hit,device):
    audio=torch.as_tensor(signal,device=device,dtype=torch.float64)
    i=torch.arange(0,emb.HOP*emb.N-WINDOW+1,STEP,device=device)
    windows=audio.unfold(0,WINDOW,1)
    second=i[:,None]+hit["second"]+torch.arange(-RADIUS,RADIUS+1,device=device)
    valid=(second>=0)&(second<len(windows))&(second>=hit["first"]+i[:,None]+WINDOW)
    left=windows[i+hit["first"]]
    right=windows[second.clamp(0,len(windows)-1)]
    left=left-left.mean(1,keepdim=True)
    right=right-right.mean(2,keepdim=True)
    valid&=left.square().mean(1)[:,None]>=blind.MIN_RMS**2
    valid&=right.square().mean(2)>=blind.MIN_RMS**2
    corr=torch.bmm(torch.nn.functional.normalize(right,dim=2),
                   torch.nn.functional.normalize(left,dim=1)[:,:,None]).squeeze(2)
    peak,at=corr.masked_fill(~valid,-1).max(1)
    assert peak.device.type==device
    return dict(peaks=[round(v,7) for v in peak.tolist()],
                shifts=(at-RADIUS).tolist(),median=round(float(peak.median()),7))


if __name__=="__main__":
    torch.set_num_threads(3)
    rows=json.loads((emb.HERE/"fusion_replay.json").read_text("utf8"))["rows"]
    for index in prior.ROWS:
        for ratio,x,_ in prior.stimuli(blind.read_pcm(prior.AUDIO/f"train_{index}.wav")):
            row=next(r for r in rows if r["source"]==index and r["ratio"]==ratio)
            assert row["input_sha256"]==hashlib.sha256(x.astype("<f8").tobytes()).hexdigest()
            out=local_audio(x,row["embedding"],"cpu")
            print(index,ratio,round(out["median"],3),[round(v,3) for v in out["peaks"]],flush=True)
