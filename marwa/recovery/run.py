"""Offline CUDA evidence generation, run as python -m marwa.recovery.run."""
import argparse
import json
import os
from pathlib import Path
import random
import subprocess

from ..retry import RETRY, mark
from .policy import FREE, alternate, menus

HERE = Path(__file__).parent
SEAL = "f20afba25730c6a8da2c684b672aed1f71eccb0aa5f930ec481454a7734b00d8"
BATCH = 6


def read(path):
    return json.loads(path.read_bytes())


def inputs(unseen):
    if unseen:
        return [{"source": r["source"], "options": r["options"]}
                for r in read(HERE / "unseen.json")]
    return [{k: r[k] for k in ("source", "options", "base", "retry")}
            for name in ("gpu.json", "challenge.json")
            for r in read(HERE.parent / name)["rows"]]


def jobs(rows, prompt):
    todo = []
    for i, row in enumerate(rows):
        source = row["source"]
        if "base" not in row:
            todo.append((i, "base", prompt + source))
            todo.append((i, "retry", RETRY + mark(source)))
        other = alternate(source)
        if other is not None:
            todo.append((i, "converted", RETRY + mark(other)))
        todo.append((i, "free", FREE + source))
    random.Random(311226).shuffle(todo)
    return todo


def run(models, unseen, out):
    if out.exists():
        raise FileExistsError(out)
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
                      HF_HUB_DISABLE_PROGRESS_BARS="1")
    import inference as lab
    import torch
    from transformers import (AutoModelForCausalLM, AutoModelForSequenceClassification,
                              AutoTokenizer, GenerationConfig)

    if unseen and lab.sha(HERE / "unseen.json") != SEAL:
        raise ValueError("Holdout digest mismatch")
    gpu = subprocess.check_output(
        ["nvidia-smi", "--query-gpu=name,memory.total,memory.used,utilization.gpu",
         "--format=csv,noheader,nounits"], text=True).strip()
    if len(gpu.splitlines()) != 1 or int(gpu.split(",")[-2]) > 1200 or int(gpu.split(",")[-1]) > 15:
        raise RuntimeError("The lab requires a single idle GPU")
    torch.cuda.set_per_process_memory_fraction(.83)
    torch.set_num_threads(3)
    torch.manual_seed(281226)
    rows = inputs(unseen)
    tasks = jobs(rows, lab.PROMPT)
    print(gpu, len(tasks), "translations,", 6*len(rows), "menus", flush=True)
    local = dict(local_files_only=True, trust_remote_code=False)
    tok = AutoTokenizer.from_pretrained(models / lab.QWEN, padding_side="left", **local)
    model = AutoModelForCausalLM.from_pretrained(
        models / lab.QWEN, dtype=torch.bfloat16, use_safetensors=True, **local).eval().cuda()
    eos = model.generation_config.eos_token_id
    eos = [eos] if isinstance(eos, int) else eos
    cfg = GenerationConfig(do_sample=False, max_new_tokens=64,
                           eos_token_id=eos, pad_token_id=tok.pad_token_id)

    def encode(prompts):
        texts = [tok.apply_chat_template([dict(role="user", content=t)], tokenize=False,
                                         add_generation_prompt=True) for t in prompts]
        return tok(texts, add_special_tokens=False, padding=True, return_tensors="pt").to("cuda")

    letters = [tok.encode(x, add_special_tokens=False) for x in "ABC"]
    if any(len(token) != 1 for token in letters):
        raise ValueError("Expected single-token choice labels")
    ids = [x[0] for x in letters]
    with torch.inference_mode():
        # No options or targets enter generation.
        for start in range(0, len(tasks), BATCH):
            group = tasks[start:start+BATCH]
            batch = encode([t for _, _, t in group])
            new = model.generate(**batch, generation_config=cfg)[:, batch.input_ids.shape[1]:]
            for (i, key, _), answer in zip(group, new.tolist(), strict=True):
                rows[i][key] = dict(translation=tok.decode(answer, skip_special_tokens=True).strip(),
                                    eos=any(x in eos for x in answer))
            if start % 24 == 0:
                print("translated", start+len(group), flush=True)
        # The separate bilingual check sees both candidates and a reject choice.
        for i, row in enumerate(rows):
            batch = encode(list(menus(row["source"], row["options"])))
            logits = model(**batch, use_cache=False, logits_to_keep=1).logits[:, -1, ids].float()
            row["votes"] = logits.softmax(-1).tolist()
            if i % 16 == 0:
                print("bilingual checks", i+1, flush=True)
    peak = torch.cuda.max_memory_allocated()
    del model, tok
    torch.cuda.empty_cache()
    torch.cuda.reset_peak_memory_stats()
    nli = AutoModelForSequenceClassification.from_pretrained(
        models / lab.NLI, dtype=torch.float32, use_safetensors=True, **local).eval().cuda()
    tokens = AutoTokenizer.from_pretrained(models / lab.NLI, **local)
    if nli.config.id2label[1] != "entailment":
        raise ValueError("Unexpected NLI label order")
    with torch.inference_mode():
        for i, key, _ in tasks:
            a, b = rows[i]["options"]
            s = rows[i][key]["translation"]
            pair = tokens([s, a, s, b], [a, s, b, s], padding=True, return_tensors="pt").to("cuda")
            rows[i][key]["scores"] = nli(**pair).logits.softmax(-1)[:, 1].tolist()

    weights = {p.name: lab.sha(p) for name in lab.PINS
               for p in sorted((models / name).glob("model*.safetensors"))}
    if weights != read(HERE.parent / "environment.json")["weights"]:
        raise ValueError("Wrong model files")
    paths = ["inference.py", "replay.py", "marwa/anchors.py", "marwa/retry.py",
             "marwa/recovery/policy.py", "marwa/recovery/run.py"]
    paths += (["marwa/recovery/unseen.json"] if unseen else
              ["marwa/gpu.json", "marwa/challenge.json"])
    env = dict(gpu=gpu, models=lab.PINS, weights=weights,
               files={name: lab.sha(Path(name)) for name in paths},
               torch=torch.__version__, cuda=torch.version.cuda, transformers=lab.transformers.__version__,
               batch=BATCH, peak_mib=[round(v/2**20, 1) for v in (peak, torch.cuda.max_memory_allocated())],
               fresh_generations=len(tasks), menus=6 * len(rows))
    with out.open("x", encoding="utf8", newline="\n") as f:
        json.dump(dict(environment=env, rows=rows), f, ensure_ascii=False, indent=2)
        f.write("\n")
    print(out, flush=True)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--models", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--unseen", action="store_true")
    args = ap.parse_args()
    run(args.models, args.unseen, args.out)
