"""Replay the last policy on the new material, providing no answers or categories."""
import argparse
import json
from pathlib import Path
from unittest.mock import patch

from ..recovery import run
from .likelihood import HERE, sha, inputs

SEAL = "a12868cd263e02129fb6d3a2a0a3b7803faf77e0503ae016a35e87a1982bdd9a"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", type=Path, required=True)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args()
    if sha(HERE / "unseen.json") != SEAL:
        raise ValueError("Unexpected fresh test")
    with patch.object(run, "inputs", lambda unseen: inputs(True)):
        run.run(args.models, True, args.out)
    data = run.read(args.out)
    env = data["environment"]
    env["cohort"] = "kirtan"
    for name in ("baseline.py", "unseen.json", "likelihood.py"):
        env["files"]["marwa/kirtan/" + name] = sha(HERE / name)
    with args.out.open("w", encoding="utf8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
