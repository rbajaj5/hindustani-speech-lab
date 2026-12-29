"""Generate listening and inspection tables from retained evidence."""
from pathlib import Path
from replay import load
import json


def build():
    manifest=json.loads(Path("audio/manifest.json").read_text(encoding="utf8"))
    speech=json.loads(Path("results/speech.json").read_text(encoding="utf8"))
    out=["# Parallel listening test","",
         "Google FLEURS validation speech, India Hindi and Pakistan Urdu dataset configurations. "
         "Not a claim about birthplace or regional dialect. Each clip links to a complete WAV. "
         "The reference is the parallel English item, not necessarily a literal back-translation.",
         "","[Manifest, original file names and hashes](manifest.json) · [GPU outputs](../results/speech.json)",""]
    for r,t in zip(manifest["items"],speech["rows"],strict=True):
        assert r["file"]==t["file"]
        if r["language"]=="hi_in":
            out.extend([f'## Item {r["id"]}',"",f'English reference: {r["english"]}',""])
        out+=[f'**[Listen: {r["language"]} · {r["samples"]/16000:.2f} s]({r["file"]})**',"",
              r["text"],"",f'SeamlessM4T: {t["translation"]}',""]
    out+=["## Attribution","",
          "[Google FLEURS](https://huggingface.co/datasets/google/fleurs), Conneau et al., "
          "[FLEURS: Few-shot Learning Evaluation of Universal Representations of Speech](https://arxiv.org/abs/2205.12446), "
          "[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). "
          "Validation items hi_in and ur_pk with en_us reference text. Converted from floating point to 16-bit PCM, "
          "16 kHz mono, no trimming. Model translations are generated research outputs, not FLEURS annotations."]
    Path("audio/README.md").write_text("\n".join(out)+"\n",encoding="utf8")
    groups=load(Path("results"))
    out=["# Text pilot","",
         "Original prompts, not attributed speech. Each row is translated independently. "
         "The verifier compares the result with two prepared options. "
         "See [the raw scores](translations.json) for both entailment directions per option. "
         "A selection can be wrong even when the model is confident.",""]
    for track,group in groups.items():
        out+=["## "+track.replace("_"," ").title(),""]

        for name,items in group.items():
            out+=["### "+name.title(),"",*[f'{i}. {s}' for i,s in enumerate(items[0]["choices"],1)],"",
                  "| Input | Qwen translation | Intended | Selected |","|---|---|---:|---:|"]
            for c in items:
                selected="Abstain" if c["selected"] is None else str(c["selected"]+1)
                out.append(f'| {c["source"]} | {c["translation"]} | {c["intended"]+1} | {selected} |')
            out.append("")
    Path("results/README.md").write_text("\n".join(out).rstrip()+"\n",encoding="utf8")


if __name__=="__main__":
    build()
