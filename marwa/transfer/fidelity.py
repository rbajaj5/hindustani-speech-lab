"""CUDA single-candidate checks. No answer key, family or rival enters a prompt."""
import argparse
import json
import os
from pathlib import Path
import subprocess

from ..kirtan.likelihood import HERE as PRIOR, inputs, read, sha

HERE = Path(__file__).parent
BATCH = 10


def examples(fresh):
    if fresh:
        return [{k: r[k] for k in ("source", "options")} for r in read(HERE / "unseen.json")]
    return inputs(False) + inputs(True)


CONTEXT = ("The source is Hindi in Latin or Devanagari script. A raagi is a musician, "
           "kirtan is devotional singing and a gurdwara is a Sikh place of worship. ")
CHECKS = (
    "Does the English fully preserve the meaning of the Hindi? Check who does what, "
    "the question being asked, quantities, timing, negation, and the scope of 'only'. "
    "Allow natural paraphrases and differences in transliteration.",
    "Audit this proposed translation. Look for any change to a participant, number, "
    "action, event order, restriction or comparison. For questions, check that the "
    "same answer would satisfy both. Reject a missing or invented detail.",
)
LABELS = (("Yes", "No"), ("Faithful", "Incorrect"))


def prompts(source, option):
    for check, (accept, reject) in zip(CHECKS, LABELS, strict=True):
        for a, b in ((accept, reject), (reject, accept)):
            yield (f"{CONTEXT}{check}\nHindi: {source}\nEnglish: {option}\n"
                   f"A. {a}\nB. {b}\nReply with just A or B.")


def run(models, out, fresh):
    if out.exists():
        raise FileExistsError(out)
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
                      HF_HUB_DISABLE_PROGRESS_BARS="1")
    import torch
    import inference as lab

    rows = examples(fresh)
    gpu = subprocess.check_output(
        ["nvidia-smi", "--query-gpu=name,memory.total,memory.used,utilization.gpu",
         "--format=csv,noheader,nounits"], text=True).strip()
    if len(gpu.splitlines()) != 1 or int(gpu.split(",")[-2]) > 1200 or int(gpu.split(",")[-1]) > 15:
        raise RuntimeError("Use one idle GPU for the lab")
    torch.cuda.set_per_process_memory_fraction(.83)
    torch.set_num_threads(3)
    torch.manual_seed(281226)
    print(gpu, len(rows), "rows", flush=True)
    folder = models / lab.QWEN
    local = dict(local_files_only=True, trust_remote_code=False)
    tok = lab.AutoTokenizer.from_pretrained(folder, padding_side="left", **local)
    model = lab.AutoModelForCausalLM.from_pretrained(
        folder, dtype=torch.bfloat16, use_safetensors=True, **local).eval().cuda()
    ids = [tok.encode(c, add_special_tokens=False) for c in "AB"]
    if any(len(x) != 1 for x in ids):
        raise ValueError("Expected single token labels")
    jobs = []
    for r in rows:
        r["logits"] = []
        for opt in r["options"]:
            dest = []
            r["logits"].append(dest)
            for prompt in prompts(r["source"], opt):
                jobs.append((tok.apply_chat_template([dict(role="user", content=prompt)],
                                                      tokenize=False, add_generation_prompt=True), dest))
    # Preserve the four prompt positions in the archived record.
    with torch.inference_mode():
        for start in range(0, len(jobs), BATCH):
            group = jobs[start:start+BATCH]
            batch = tok([p for p, _ in group], padding=True, add_special_tokens=False,
                        return_tensors="pt").to("cuda")
            logits = model(**batch, use_cache=False, logits_to_keep=1).logits
            pairs = logits[:, -1, [ids[0][0], ids[1][0]]].float().tolist()
            for (_, dest), values in zip(group, pairs, strict=True):
                dest.append(values)
            if start % 200 == 0:
                print("Checked", start + len(group), "of", len(jobs), flush=True)
    weights = {p.name: sha(p) for p in sorted(folder.glob("model*.safetensors"))}
    expected = read(PRIOR.parent / "environment.json")["weights"]
    if not weights or any(expected[k] != v for k, v in weights.items()):
        raise ValueError("Model weights differ")
    env = dict(gpu=gpu, model=lab.PINS[lab.QWEN], weights=weights, torch=torch.__version__,
               transformers=lab.transformers.__version__, cuda=torch.version.cuda,
               dtype="bfloat16", prompts=len(jobs), batch=BATCH, script=sha(Path(__file__)),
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
