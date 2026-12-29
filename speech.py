"""Matched FLEURS read speech, independent of the authored text queue experiment."""
import argparse
import json
import subprocess
import wave
import io
from pathlib import Path
from time import perf_counter
from urllib.parse import urlparse
from inference import sha

CORPUS="google/fleurs"
LANGS=("hi_in","ur_pk")
IDS=(1512,1513,1528,1531)
MODEL="facebook/seamless-m4t-v2-large"
REV="5f8cc790b19fc3f67a61c105133b20b34e3dcb76"


def save(path,v):
    path.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+"\n").encode())


def collect(dest):
    import requests
    from scipy.io import wavfile
    import numpy as np
    import hashlib
    if (dest/"manifest.json").exists():
        raise FileExistsError(dest)
    rows={}
    for code in (*LANGS,"en_us"):
        response=requests.get("https://datasets-server.huggingface.co/first-rows",
          params=dict(dataset=CORPUS,config=code,split="validation"),timeout=35)
        response.raise_for_status()
        raw=response.json()
        assert raw["config"]==code and raw["split"]=="validation"
        for item in raw["rows"]:
            r=item["row"]
            if r["id"] in IDS:
                rows.setdefault((code,r["id"]),r)
    dest.mkdir(parents=True,exist_ok=True)
    manifest=[]
    for k in IDS:
        for code in LANGS:
            r=rows[code,k]
            name=f"{code}_{k}.wav"
            url=r["audio"][0]["src"]
            assert urlparse(url).hostname=="datasets-server.huggingface.co"
            response=requests.get(url,timeout=35)
            response.raise_for_status()
            data=response.content
            sr,x=wavfile.read(io.BytesIO(data))
            samples=len(x)
            assert sr==16000 and x.ndim==1 and x.dtype.kind=="f" and np.isfinite(x).all()
            assert samples==r["num_samples"]
            pcm=np.clip(np.rint(x.astype(float)*32768),-32768,32767).astype("<i2")
            if (dest/name).exists():
                assert np.array_equal(wavfile.read(dest/name)[1],pcm)
            else:
                wavfile.write(dest/name,sr,pcm)
            manifest.append(dict(language=code,id=k,utterance=r["path"].split("/")[-1],
                    original_wav_sha256=hashlib.sha256(data).hexdigest(),
                    file=name,samples=samples,sha256=sha(dest/name),text=r["raw_transcription"],
                    english=rows["en_us",k]["raw_transcription"]))
            print(code,k,samples,flush=True)
    save(dest/"manifest.json",dict(corpus=CORPUS,split="validation",license="CC-BY-4.0",items=manifest))


def run(dest,model,out):
    import torch
    import numpy as np
    from transformers import SeamlessM4Tv2ForSpeechToText, SeamlessM4TFeatureExtractor
    if out.exists():
        raise FileExistsError(out)
    info=subprocess.check_output(["nvidia-smi","--query-gpu=name,memory.used,utilization.gpu",
                                  "--format=csv,noheader,nounits"],text=True).strip()
    if len(info.splitlines())!=1 or int(info.split(",")[-2])>1200 or int(info.split(",")[-1])>15:
        raise RuntimeError("GPU busy; defer")
    torch.cuda.set_per_process_memory_fraction(.7)
    torch.set_num_threads(3)
    torch.manual_seed(281226)
    processor=SeamlessM4TFeatureExtractor.from_pretrained(model,local_files_only=True)
    net=SeamlessM4Tv2ForSpeechToText.from_pretrained(model,local_files_only=True,
                      dtype=torch.bfloat16,use_safetensors=True).eval().cuda()
    cfg=net.generation_config
    results=[]
    with torch.inference_mode():
        for r in json.loads((dest/"manifest.json").read_text(encoding="utf8"))["items"]:
            path=dest/r["file"]
            assert sha(path)==r["sha256"]
            with wave.open(str(path)) as w:
                x=np.frombuffer(w.readframes(w.getnframes()),dtype="<i2").astype("float32")/32768
            torch.cuda.synchronize()
            start=perf_counter()
            batch=processor(x,sampling_rate=16000,return_tensors="pt")
            args={k:v.cuda().to(net.dtype) if v.is_floating_point() else v.cuda()
                  for k,v in batch.items()}
            # Same speech translation model as the Bengali work. Stop before the vocoder.
            result=net.generate(**args,tgt_lang="eng",return_dict_in_generate=True,
                                max_new_tokens=100,num_beams=1,do_sample=False)
            ids=result.sequences[0].tolist()
            elapsed=(perf_counter()-start)*1000
            assert ids[1]==cfg.text_decoder_lang_to_code_id["eng"]
            text="".join(cfg.id_to_text[str(t)] for t in ids[2:] if t>3).replace("▁"," ").strip()
            results.append(dict(file=path.name,translation=text,ms=round(elapsed,2),token_ids=ids))
            print(path.name,text,flush=True)
    save(out,dict(gpu=info,torch=torch.__version__,cuda=torch.version.cuda,peak_mib=round(
        torch.cuda.max_memory_allocated()/2**20,1),model=MODEL,revision=REV,
        weights={p.name:sha(p) for p in sorted(model.glob("*.safetensors"))},
        evidence=sha(dest/"manifest.json"),code=sha(Path(__file__)),rows=results))


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("--data",type=Path,default=Path("audio"))
    p.add_argument("--model",type=Path,default=Path("models/seamless"))
    p.add_argument("--out",type=Path,default=Path("results/speech.json"))
    p.add_argument("--collect",action="store_true")
    args=p.parse_args()
    if args.collect:
        collect(args.data)
    else:
        run(args.data,args.model,args.out)
