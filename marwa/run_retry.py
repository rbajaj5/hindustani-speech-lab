"""Run all ablations on CUDA. From the lab root use python -m marwa.run_retry --help."""
import argparse
import json
import os
import random
from pathlib import Path
from unittest.mock import patch

from .checks import cases
from .pilots import PILOTS
from .retry import RETRY, mark


def requests(original_prompt):
    """Build opaque single inputs. Withhold the answer index from both GPU models."""
    work = []
    for i, (group, text, options, _) in enumerate(cases()):
        prompts = {"base": original_prompt + text, "retry": RETRY + mark(text)}
        if group == "original":
            prompts.update({key: p + text for key, p in PILOTS.items()})
        for stage, prompt in prompts.items():
            work.append((i, stage, prompt, options))
    random.Random(281226).shuffle(work)
    return work


def run(models, out):
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
                      HF_HUB_DISABLE_PROGRESS_BARS="1")
    import inference

    work = requests(inference.PROMPT)

    def inputs():
        for j, (_, _, prompt, options) in enumerate(work):
            # The shared runner sends only the full prompt to Qwen. Each request
            # has one sentence, so the runner's local version is always zero.
            yield "blind", str(j), options, (prompt,)

    with patch.object(inference, "PROMPT", ""), patch.object(inference, "cases", inputs):
        inference.run(models, out)

    def read(name):
        return json.loads((out / name).read_bytes())

    env = read("environment.json")
    env["experiment"] = {n: inference.sha(Path("marwa") / n) for n in
                         ("study.py", "checks.py", "pilots.py", "retry.py", "run_retry.py")}
    rows = [{"set": group, "source": source, "options": options, "target": target}
            for group, source, options, target in cases()]
    for j, (r, (i, stage, prompt, _)) in enumerate(
            zip(read("translations.json"), work, strict=True)):
        if r["topic"] != str(j) or r["source"] != prompt or r["version"] != 0:
            raise ValueError("Unexpected GPU record")
        rows[i][stage] = {k: r[k] for k in ("translation", "eos", "scores")}
    with (out / "gpu.json").open("x", encoding="utf8", newline="\n") as f:
        json.dump(dict(environment=env, rows=rows), f, ensure_ascii=False, indent=2)
        f.write("\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", type=Path, required=True, help="Cached weights")
    parser.add_argument("--out", type=Path, required=True, help="New run directory")
    args = parser.parse_args()
    run(args.models, args.out)
