"""Closed two-candidate retrieval experiment, not a speech accuracy estimate."""
import argparse
import json
import hashlib
import subprocess
from pathlib import Path
from time import perf_counter
import torch
import transformers
from transformers import AutoTokenizer, AutoModelForCausalLM, AutoModelForSequenceClassification, GenerationConfig
from prompts import cases

QWEN="Qwen3-4B-Instruct-2507"
NLI="nli-deberta-v3-base"
PINS={QWEN:("Qwen/"+QWEN,"cdbee75f17c01a7cc42f958dc650907174af0554"),
      NLI:("cross-encoder/"+NLI,"6c749ce3425cd33b46d187e45b92bbf96ee12ec7")}
PROMPT=("Translate the following Hindustani sentence into English. Preserve who does what, "
        "word order when it marks sequence, negation, numbers, units and question type. "
        "Return only the translation.\nSentence: ")


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f,"sha256").hexdigest()


def get(folder):
    from huggingface_hub import snapshot_download
    for key,(name,revision) in PINS.items():
        snapshot_download(name,revision=revision,local_dir=folder/key,
                          allow_patterns=["*.json","model*.safetensors","spm.model","merges.txt"],
                          ignore_patterns=["*/*"])


@torch.inference_mode()
def run(folder,out):
    if out.exists():
        raise FileExistsError(out)
    gpu=subprocess.check_output(["nvidia-smi","--query-gpu=name,memory.total,memory.used,utilization.gpu",
                                 "--format=csv,noheader,nounits"],text=True).strip()
    if len(gpu.splitlines())!=1 or int(gpu.split(",")[-2])>1200 or int(gpu.split(",")[-1])>15:
        raise RuntimeError("Defer until the single visible GPU is idle")
    print(gpu,flush=True)
    torch.cuda.set_per_process_memory_fraction(.83)
    torch.set_num_threads(3)
    torch.manual_seed(281226)
    kwargs=dict(local_files_only=True,trust_remote_code=False)
    t=AutoTokenizer.from_pretrained(folder/QWEN,**kwargs)
    m=AutoModelForCausalLM.from_pretrained(folder/QWEN,**kwargs,dtype=torch.bfloat16,
                                          use_safetensors=True).eval().cuda()
    cfg=GenerationConfig(do_sample=False,max_new_tokens=64,eos_token_id=m.generation_config.eos_token_id,
                         pad_token_id=t.pad_token_id)
    def translate(s):
        message=[{"role":"user","content":PROMPT+s}]
        prompt=t.apply_chat_template(message,tokenize=False,add_generation_prompt=True)
        tokens=t(prompt,add_special_tokens=False,return_tensors="pt").to("cuda")
        result=m.generate(**tokens,generation_config=cfg)[0,tokens.input_ids.shape[1]:].tolist()
        return t.decode(result,skip_special_tokens=True).strip(),result[-1] in cfg.eos_token_id
    translate("नमस्ते।")
    rows=[]
    for track,topic,options,sources in cases():
        for v,source in enumerate(sources):
            start=perf_counter()
            text,eos=translate(source)
            rows.append(dict(track=track,topic=topic,version=v,source=source,translation=text,eos=eos,
                             translation_ms=round((perf_counter()-start)*1000,2)))
        print(track,topic,flush=True)
    qpeak=torch.cuda.max_memory_allocated()
    del m,t
    torch.cuda.empty_cache()
    torch.cuda.reset_peak_memory_stats()
    tok=AutoTokenizer.from_pretrained(folder/NLI,**kwargs)
    clf=AutoModelForSequenceClassification.from_pretrained(folder/NLI,**kwargs,dtype=torch.float32,
                                          use_safetensors=True).eval().cuda()
    assert clf.config.id2label[1]=="entailment"

    def score(text,options):
        a,b=options
        batch=tok([text,a,text,b],[a,text,b,text],padding=True,return_tensors="pt").to("cuda")
        return clf(**batch).logits.softmax(-1)[:,1].tolist()
    score("Hello.",("Hello.","Goodbye."))
    pool={(x,y):options for x,y,options,_ in cases()}
    for r in rows:
        start=perf_counter()
        r["scores"]=score(r["translation"],pool[r["track"],r["topic"]])
        r["nli_ms"]=round((perf_counter()-start)*1000,2)
    meta=dict(gpu=gpu,models=PINS,torch=torch.__version__,cuda=torch.version.cuda,
              transformers=transformers.__version__,peak_allocated_mib=[round(n/2**20,1) for n in
              (qpeak,torch.cuda.max_memory_allocated())],
              weights={f.name:sha(f) for key in PINS for f in sorted((folder/key).glob("model*.safetensors"))},
              code={name:sha(Path(name)) for name in ("inference.py","prompts.py")})
    out.mkdir(parents=True)
    for key,val in [("translations",rows),("environment",meta)]:
        (out/(key+".json")).write_bytes((json.dumps(val,ensure_ascii=False,indent=2)+"\n").encode())


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--models",type=Path,default=Path("models"))
    p.add_argument("--out",type=Path,default=Path("results"))
    p.add_argument("--fetch",action="store_true")
    a=p.parse_args()
    if a.fetch:
        get(a.models)
    else:
        run(a.models,a.out)
