"""Independent text-only probe on the same two delivery histories as ritual.repeat."""
import argparse
import json
import subprocess
from pathlib import Path
from time import perf_counter

from .token import WORD

HERE = Path(__file__).parent
PROMPT = """A receiver sees two deliveries from the same Sanskrit utterance. Different source positions mean different intended occurrences. Equal source positions mean a retransmission. Unknown positions provide no evidence about delivery history. Do not reconstruct the verse from memory. Reply with just TWO to keep two occurrences, ONE to keep one, or HOLD if the evidence is insufficient."""
PROBES = {"hidden": ("?", "?"), "two": (4,5), "retry": (4,4), "reversed": (5,4)}


def message(positions):
    return PROMPT + "\n" + "\n".join(f"position={p} text={WORD}" for p in positions)


def run(model):
    from inference import QWEN, PINS, sha
    from transformers import AutoTokenizer, AutoModelForCausalLM, GenerationConfig
    import torch
    import transformers
    info = subprocess.check_output(["nvidia-smi", "--query-gpu=name,memory.used,utilization.gpu",
                                   "--format=csv,noheader,nounits"],text=True).strip()
    if len(info.splitlines()) != 1 or int(info.split(",")[-2]) > 1200 or int(info.split(",")[-1]) > 15:
        raise RuntimeError("GPU busy; defer")
    ref = json.loads((HERE.parent/"results/environment.json").read_text("utf8"))
    hashes = {p.name:sha(p) for p in sorted(model.glob("model*.safetensors"))}
    assert hashes and all(ref["weights"][k]==v for k,v in hashes.items())
    assert list(PINS[QWEN]) == ref["models"][QWEN]
    torch.cuda.set_per_process_memory_fraction(.82)
    torch.manual_seed(281226)
    torch.set_num_threads(3)
    opts = dict(local_files_only=True, trust_remote_code=False)
    tok = AutoTokenizer.from_pretrained(model,**opts)
    net = AutoModelForCausalLM.from_pretrained(model,dtype=torch.bfloat16,
        use_safetensors=True,**opts).eval().cuda()
    cfg = GenerationConfig(do_sample=False, max_new_tokens=12,
        eos_token_id=net.generation_config.eos_token_id,pad_token_id=tok.pad_token_id)
    rows = {}
    with torch.inference_mode():
        for name,pos in PROBES.items():
            prompt = message(pos)
            request = tok.apply_chat_template([{"role":"user","content":prompt}],
                                              tokenize=False,add_generation_prompt=True)
            tokens = tok(request,add_special_tokens=False,return_tensors="pt").to("cuda")
            torch.cuda.synchronize()
            start = perf_counter()
            out = net.generate(**tokens,generation_config=cfg)[0,tokens.input_ids.shape[1]:]
            torch.cuda.synchronize()
            ms = round((perf_counter()-start)*1000,2)
            reply = tok.decode(out.tolist(),skip_special_tokens=True).strip()
            rows[name] = dict(input=prompt,output=reply,token_ids=out.tolist(),generation_ms=ms)
            print(name,repr(reply),ms,flush=True)
    return dict(model=PINS[QWEN],weights=hashes,code=sha(Path(__file__)),device=info,
                torch=torch.__version__,cuda=torch.version.cuda,transformers=transformers.__version__,
                peak_mib=round(torch.cuda.max_memory_allocated()/2**20,1),rows=rows)


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--model",type=Path,required=True)
    parser.add_argument("--out",type=Path,required=True)
    args = parser.parse_args()
    if args.out.exists():
        raise FileExistsError(args.out)
    result = run(args.model)
    args.out.write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+"\n").encode())
