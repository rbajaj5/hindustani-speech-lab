"""Score the two English candidates separately on CUDA. Targets stay outside this module."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess

HERE = Path(__file__).parent
OLD = HERE.parent / "recovery"
BATCH = 12


def read(file):
    return json.loads(file.read_bytes())


def sha(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def inputs(fresh):
    files = [HERE / "unseen.json"] if fresh else [
        OLD / name for name in ("heldout.json", "known.json", "time.json", "research.json")]
    rows = []
    for path in files:
        doc = read(path)
        for r in (doc if fresh else doc["rows"]):
            rows.append({"source": r["source"], "options": r["options"]})
    return rows


CONTEXT = ("The text concerns Indian music and Sikh devotional singing. A raagi is a musician, "
           "kirtan is devotional singing, and a gurdwara is a Sikh place of worship. "
           "Preserve names including raga names. Keep roles, emphasis, numbers, negation "
           "and the sequence of events. Output only the translation.")
NEUTRAL = "[text unavailable]"


def pairs(source, option):
    script = "Devanagari" if any("\u0900" <= c <= "\u097f" for c in source) else "Latin"
    forward = f"Translate Hindi written in {script} script to English. {CONTEXT}\nHindi: "
    backward = f"Translate English to Hindi written in {script} script. {CONTEXT}\nEnglish: "
    yield "en", forward + source, option
    yield "blank", forward + NEUTRAL, option
    yield "hi", backward + option, source


def run(models, out, fresh):
    if out.exists():
        raise FileExistsError(out)
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
                      HF_HUB_DISABLE_PROGRESS_BARS="1")
    import torch
    import inference as lab

    gpu = subprocess.check_output(
        ["nvidia-smi", "--query-gpu=name,memory.total,memory.used,utilization.gpu",
         "--format=csv,noheader,nounits"], text=True).strip()
    if len(gpu.splitlines()) != 1 or int(gpu.split(",")[-2]) > 1200 or int(gpu.split(",")[-1]) > 15:
        raise RuntimeError("Use one idle GPU as in the lab run")
    torch.cuda.set_per_process_memory_fraction(.83)
    torch.set_num_threads(3)
    torch.manual_seed(281226)
    rows = inputs(fresh)
    print(gpu, len(rows), "inputs", flush=True)
    folder = models / lab.QWEN
    kw = dict(local_files_only=True, trust_remote_code=False)
    tok = lab.AutoTokenizer.from_pretrained(folder, padding_side="right", **kw)
    model = lab.AutoModelForCausalLM.from_pretrained(
        folder, dtype=torch.bfloat16, use_safetensors=True, **kw).eval().cuda()

    def score(batch):
        sequences, lengths = [], []
        for prompt, answer in batch:
            request = tok.apply_chat_template([dict(role="user", content=prompt)],
                                              tokenize=False, add_generation_prompt=True)
            prefix = tok.encode(request, add_special_tokens=False)
            target = tok.encode(answer, add_special_tokens=False)
            if not prefix or not target:
                raise ValueError("Empty scoring sequence")
            sequences.append(prefix + target)
            lengths.append((len(prefix), len(target)))
        # Right padding cannot affect a target earlier in a causal sequence.
        x = tok.pad({"input_ids": sequences}, padding=True, return_tensors="pt").to("cuda")
        hidden = model.model(**x, use_cache=False).last_hidden_state
        states, labels = [], []
        for i, (p, n) in enumerate(lengths):
            states.append(hidden[i, p-1:p+n-1])
            labels.append(x.input_ids[i, p:p+n])
        # Only response tokens enter the sum. Do not reward short prompts or pad tokens.
        y = torch.cat(labels)
        loss = []
        for start, h in enumerate(torch.cat(states).split(64)):
            gold = y[start*64:start*64+len(h)]
            loss.append(torch.nn.functional.cross_entropy(
                model.lm_head(h).float(), gold, reduction="none"))
        segments = torch.cat(loss).split([n for _, n in lengths])
        return [{"sum": round(part.sum().item(), 6), "tokens": len(part)} for part in segments]

    jobs = {}
    for row in rows:
        row["costs"] = [{}, {}]
        for opt, data in zip(row["options"], row["costs"], strict=True):
            for name, prompt, response in pairs(row["source"], opt):
                jobs.setdefault((prompt, response), []).append((data, name))
    work = sorted(jobs, key=lambda pair: sum(map(len, pair)))
    with torch.inference_mode():
        for start in range(0, len(work), BATCH):
            batch = work[start:start+BATCH]
            for key, values in zip(batch, score(batch), strict=True):
                for data, name in jobs[key]:
                    data[name] = values
            if start % (10*BATCH) == 0:
                print("Scored", start + len(batch), "of", len(jobs), flush=True)
    weights = {p.name: sha(p) for p in sorted(folder.glob("model*.safetensors"))}
    expected = read(OLD.parent / "environment.json")["weights"]
    if not weights or any(expected[k] != v for k, v in weights.items()):
        raise ValueError("Model weights differ")
    env = dict(gpu=gpu, model=lab.PINS[lab.QWEN], weights=weights, torch=torch.__version__,
               transformers=lab.transformers.__version__, cuda=torch.version.cuda,
               dtype="bfloat16", batch=BATCH, scored=len(work), script=sha(Path(__file__)),
               peak_mib=round(torch.cuda.max_memory_allocated()/2**20, 1))
    with out.open("x", encoding="utf8", newline="\n") as f:
        json.dump(dict(environment=env, rows=rows), f, ensure_ascii=False, indent=2)
        f.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--fresh", action="store_true")
    a = parser.parse_args()
    run(a.models, a.out, a.fresh)
