"""Score the eight translated clips on CUDA and run every within-talk pairing."""
import argparse
import hashlib
import json
import subprocess
from collections import Counter
from itertools import combinations
from pathlib import Path
from statistics import mean

from replay import OUTCOMES, POLICIES, SCENARIOS, SEED, TRIALS, CUT, select, tape, replay

HERE = Path(__file__).resolve().parent
CITIES = ("Hyderabad", "Lucknow")


def read(path):
    return json.loads(path.read_text(encoding="utf8"))


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def score(model, manifest, out):
    from inference import NLI, PINS, sha
    from speech import save
    import torch
    import transformers as tr
    gpu = subprocess.check_output(["nvidia-smi", "--query-gpu=name,memory.used,utilization.gpu",
                                   "--format=csv,noheader,nounits"], text=True).strip()
    if len(gpu.splitlines()) != 1 or int(gpu.split(",")[-2]) > 1200 or int(gpu.split(",")[-1]) > 15:
        raise RuntimeError("GPU busy; defer")
    torch.cuda.set_per_process_memory_fraction(.25)
    torch.set_num_threads(3)
    torch.manual_seed(SEED)
    tok = tr.AutoTokenizer.from_pretrained(model, local_files_only=True)
    net = tr.AutoModelForSequenceClassification.from_pretrained(
        model, local_files_only=True, dtype=torch.float32, use_safetensors=True).eval().cuda()
    assert net.config.id2label[1] == "entailment"
    speech = read(out/"speech.json")
    assert speech["evidence"] == sha(manifest)
    rows = read(manifest)["items"]
    for clip, result in zip(rows, speech["rows"], strict=True):
        assert clip["file"] == result["file"]
        clip["english"] = result["translation"]
        clip["complete"] = result["token_ids"][-1] == 3
    with torch.inference_mode():
        for row in rows:
            options = [r for r in rows if r["city"] == row["city"]]
            premises, conclusions = [], []
            for r in options:
                premises.extend((row["english"], r["option"]))
                conclusions.extend((r["option"], row["english"]))
            inputs = tok(premises, conclusions, padding=True, return_tensors="pt").to("cuda")
            probs = net(**inputs).logits.softmax(-1)[:, 1].reshape(-1, 2).tolist()
            row["scores"] = {r["id"]: p for r, p in zip(options, probs, strict=True)}
            print(row["file"], row["complete"], {k:round(min(p), 3) for k,p in row["scores"].items()})
    save(out/"manifest.json", read(manifest))
    save(out/"scores.json", dict(model=PINS[NLI], gpu=gpu, peak_mib=round(
        torch.cuda.max_memory_allocated()/2**20, 1), torch=torch.__version__, cuda=torch.version.cuda,
        transformers=tr.__version__, weights={p.name:sha(p) for p in model.glob("*.safetensors")},
        speech_sha256=sha(out/"speech.json"), rows=rows))


def decisions(pair):
    return [select([s for other in pair for s in row["scores"][other["id"]]], row["complete"])
            for row in pair]


def summarize(outputs, rows):
    result = {}
    for policy, events in outputs.items():
        counts = Counter(OUTCOMES[e] for e, _ in events)
        result[policy] = {name:counts[name] for name in OUTCOMES}
        times = [when for _, when in events if when >= 0]
        result[policy]["mean_play_ms_if_played"] = round(mean(times), 2) if times else None
    changes = Counter()
    examples = {}
    for i, ((a, t), (b, u)) in enumerate(zip(outputs["timer"], outputs["queue"], strict=True)):
        if (a,t) != (b,u):
            name = OUTCOMES[a] + " -> " + OUTCOMES[b]
            changes[name] += 1
            examples.setdefault(name, dict(index=i, tape=list(rows[i]), timer_ms=t, queue_ms=u))
    return dict(**result, changes=dict(changes), first_examples=examples)


def compute(out, device):
    scores = read(out/"scores.json")
    assert scores["speech_sha256"] == digest(out/"speech.json")
    data = dict(seed=SEED, profiles=SCENARIOS, policies=POLICIES, cut=CUT, trials_per_pair=TRIALS,
                scores_sha256=digest(out/"scores.json"),
                code={p.name:digest(p) for p in (HERE/"compare.py", HERE/"prepare.py",
                                                 HERE.parent/"replay.py", HERE/"cuts.json")})
    groups = {}
    for city in CITIES:
        clips = [r for r in scores["rows"] if r["city"] == city]
        assert len(clips) == 4
        for pair in combinations(clips, 2):
            name = "+".join(r["id"] for r in pair)
            picks = decisions(pair)
            versions = [(v is not None, v == k, 800, 800) for k,v in enumerate(picks)]
            groups[city+" "+name] = dict(picks=picks, topic="archive:"+name, versions=versions)
    data["pairs"] = groups
    for scene in SCENARIOS:
        merged = []
        for name, group in groups.items():
            # Same clocks for homologous pairs in each talk. Labels never control eligibility.
            rows = [tape(group["topic"], group["versions"], i, scene) for i in range(TRIALS)]
            merged.extend(rows)
        results = replay(merged, device)
        for i, group in enumerate(groups.values()):
            ids = slice(i*TRIALS,(i+1)*TRIALS)
            group[scene] = summarize({k:v[ids] for k,v in results.items()}, merged[ids])
        summaries = {}
        for i, name in enumerate((*CITIES,"pooled")):
            ids = slice(i*6*TRIALS,(i+1)*6*TRIALS) if i<2 else slice(None)
            totals = summarize({k:v[ids] for k,v in results.items()}, merged[ids])
            del totals["first_examples"]
            summaries[name] = totals
        data[scene] = summaries
    return data


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--model", type=Path)
    p.add_argument("--manifest", type=Path, default=Path("private/urdu/manifest.json"))
    p.add_argument("--out", type=Path, default=HERE)
    args = p.parse_args()
    if args.model:
        from speech import save
        args.out.mkdir(exist_ok=True, parents=True)
        score(args.model, args.manifest, args.out)
        results = compute(args.out, "cuda")
        save(args.out/"results.json", dict(backend="cuda", scalar_checked=True, **results))
    else:
        results = compute(args.out, "cpu")
        assert dict(backend="cuda", scalar_checked=True, **json.loads(json.dumps(results))) == read(args.out/"results.json")
        print("CPU reproduction matches published GPU results.")
    for scene in SCENARIOS:
        print(scene, results[scene]["pooled"])
