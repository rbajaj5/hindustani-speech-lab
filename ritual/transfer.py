"""Freeze a small choice classifier on the earlier Bengali experiment, without Hindi input."""
import argparse
import json
import re
import subprocess
from pathlib import Path

import torch
from torch.nn import functional as F
from transformers import AutoTokenizer, AutoModelForSequenceClassification

from inference import NLI, PINS, sha
from speech import save

HERE = Path(__file__).resolve().parent
BN = "6cf5f4b04d248b61833b7444ef42becd319f44e5"
HS = "0b1ee88ed8d02acf723086e12905998ce0f4532c"
FEATURES = ["min_entailment","max_entailment","token_jaccard","bias"]


class GradMV(torch.autograd.Function):
    # PyTorch translation of gradMV, NOT a port of the whole Haskell library.
    # Vlad Firoiu, hs-nn/src/GenericTensor.hs @ 0b1ee88, MIT, see HS-NN-LICENSE.txt.
    # Haskell pullback: (outer g v, mv (transpose m) g).
    @staticmethod
    def forward(ctx, m, v):
        ctx.save_for_backward(m, v)
        return torch.mv(m, v)

    @staticmethod
    def backward(ctx, g):
        m, v = ctx.saved_tensors
        return torch.outer(g, v), torch.mv(m.T, g)


def check_port(device):
    torch.manual_seed(281226)
    x = torch.randn(7, 4, dtype=torch.float64, device=device, requires_grad=True)
    v = torch.randn(4, dtype=x.dtype, device=device, requires_grad=True)
    g = torch.randn(7, dtype=x.dtype, device=device)
    errors = []
    for a,b in zip(torch.autograd.grad(GradMV.apply(x,v),(x,v),g),
                   torch.autograd.grad(torch.mv(x,v),(x,v),g), strict=True):
        torch.testing.assert_close(a,b,rtol=1e-10,atol=1e-10)
        errors.append(float((a-b).abs().max()))
    return errors


def init(folder):
    info = subprocess.check_output(["nvidia-smi","--query-gpu=name,memory.used,utilization.gpu",
                                    "--format=csv,noheader,nounits"], text=True).strip()
    if len(info.splitlines()) != 1 or int(info.split(",")[-2]) > 1200 or int(info.split(",")[-1]) > 15:
        raise RuntimeError("GPU busy; defer")
    torch.cuda.set_per_process_memory_fraction(.25)
    torch.set_num_threads(3)
    torch.manual_seed(281226)
    tok = AutoTokenizer.from_pretrained(folder, local_files_only=True)
    net = AutoModelForSequenceClassification.from_pretrained(
        folder, local_files_only=True, dtype=torch.float32, use_safetensors=True).eval().cuda()
    assert net.config.id2label[1] == "entailment"
    return info,tok,net


@torch.inference_mode()
def features(tok,net,text,options):
    left,right = [],[]
    for option in options:
        left.extend((text,option))
        right.extend((option,text))
    batch = tok(left,right,padding=True,return_tensors="pt").to("cuda")
    scores = net(**batch).logits.softmax(-1)[:,1].reshape(-1,2).tolist()
    def words(x):
        return set(re.findall("[a-z0-9]+", x.lower()))
    a = words(text)
    return [dict(scores=s,x=[min(s),max(s),len(a & words(b))/max(1,len(a | words(b))),1.])
            for s,b in zip(scores,options,strict=True)]


def fit(x,y):
    # Fixed small regularized logistic head. No per-utterance features or target labels.
    w = x.new_zeros(x.shape[1],requires_grad=True)
    for _ in range(400):
        loss = F.binary_cross_entropy_with_logits(GradMV.apply(x,w),y) + .01*w[:-1].square().sum()
        (gradient,) = torch.autograd.grad(loss,w)
        with torch.no_grad():
            w.sub_(gradient,alpha=.5)
    return w.detach()


def train(root,folder,out):
    if out.exists():
        raise FileExistsError(out)
    def data(name):
        return json.loads((root/name).read_text("utf8"))
    inputs = ["sentences/run/source/results.json","semantic/nli/scores.json"]
    for name in inputs:
        original = subprocess.check_output(["git","-C",str(root),"show",BN+":"+name])
        assert original.replace(b"\r\n",b"\n") == (root/name).read_bytes().replace(b"\r\n",b"\n")
    refs = data(inputs[0])
    translations = {r["id"]:r["texts"][0] for r in data(inputs[1])
                    if r["source"]=="asr" and r["arm"]=="bangla"}
    assert len(refs)==len(translations)==12
    info,tok,net = init(folder)
    rows = []
    for r in refs:
        opts = [v for v in refs if v["topic"]==r["topic"]]
        assert len(opts)==2
        scores = features(tok,net,translations[r["id"]],[v["gloss"] for v in opts])
        for v,f in zip(opts,scores,strict=True):
            rows.append(dict(clip=r["id"],topic=r["topic"],option=v["id"],y=int(r["id"]==v["id"]),**f))
    x = torch.tensor([r["x"] for r in rows],device="cuda",dtype=torch.float64)
    y = x.new_tensor([r["y"] for r in rows])
    errors = check_port("cuda")
    holdout = {}
    for topic in sorted({r["topic"] for r in rows}):
        test = torch.tensor([r["topic"]==topic for r in rows],device="cuda")
        w = fit(x[~test],y[~test])
        holdout[topic] = int(((torch.mv(x[test],w)>=0)==y[test]).sum())
    weights = fit(x,y).tolist()
    obj = dict(source=BN,inputs=inputs,source_hashes={name:sha(root/name) for name in inputs},
               translated_rule="gradMV",hs_nn=HS,gradient_max_error=errors,features=FEATURES,
               objective="BCEWithLogits + 0.01 sum(nonbias weights squared)",steps=400,lr=.5,
               leave_one_topic_out_correct_of_four=holdout,weights=weights,cut=.5,rows=rows,
               gpu=info,torch=torch.__version__,cuda=torch.version.cuda,model=PINS[NLI],
               hashes={f.name:sha(f) for f in folder.glob("*.safetensors")},code=sha(Path(__file__)))
    save(out,obj)
    print(info,errors,weights,holdout,sha(out))


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--source",type=Path,default=Path("../assured-speech-translation"))
    ap.add_argument("--model",type=Path,default=Path("models/nli-deberta-v3-base"))
    ap.add_argument("--out",type=Path,default=HERE/"frozen.json")
    args=ap.parse_args()
    train(args.source,args.model,args.out)
