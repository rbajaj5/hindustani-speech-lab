# Experiment record

## Evidence boundaries

| Evidence | Included | Use |
|---|---|---|
| [Judeo-Urdu](urdu/judeo_urdu/README.md) | Three titles and one phrase in Hebrew script | Text lookup with source spellings and editorial aliases. No speech, model inference or replay. |
| [Hindi lecture experiment](ritual/README.md) | 16 archived speech excerpts, four talks | GPU translation, Bengali-trained option scorer vs fixed gate, matched CUDA timing and veto checks. No venue counts or live-ceremony claims. |
| [Hyderabad and Lucknow](urdu/README.md) | 8 speech clips, 2 talks | GPU speech-to-English, candidate checks and simulated queue replay; not a dialect comparison |
| [FLEURS validation](audio/manifest.json) | 4 prompt IDs × 2 locale configurations | GPU speech-to-English-text, no replay or dialect classification |
| [Authored prompts](prompts.py) | 20 two-version pairs | GPU translation, closed-choice English semantic checks, GPU queue replay |
| [Project BoLI](sources/README.md#community-collections) | 300 public links | Listening leads only. Audio access and contribution terms remain at source. |
| [Akashvani](sources/README.md#indian-urdu-and-hindi) | 36 links | Dated language/city listings; not a speaker provenance claim |
| [Ritual Hindi](RITUAL_HINDI.md) | Public sources, invitation and annotation plan | No verified caste-labelled recordings, trained voices or private data |

The [UN area register](https://unstats.un.org/unsd/methodology/m49/overview/) serves as a geographical checklist, not a list of dialects, independent states or confirmed communities. [Project BoLI](https://boli.unreal-tece.co.in/showcase/collections/project-boli) provides public previews and its own governance terms. [Akashvani Hyderabad](https://newsonair.gov.in/regional-units/hyderabad/) and [Lucknow](https://newsonair.gov.in/regional-units/lucknow/) distinguish the listed Urdu services. All external recordings other than the credited FLEURS samples remain at their original hosts. Follow the source's applicable permissions for any further use.

## Speech

Use the first record for each of four shared validation IDs (1512, 1513, 1528, 1531) in the [FLEURS](https://huggingface.co/datasets/google/fleurs) preview for hi_in and ur_pk with en_us for context. This convenience sample was chosen after inspecting available topic references, not sampled from a population. Source file identifiers and digests, audio conversion and attribution are [documented here](audio/README.md#attribution). We do not rely on the public preview order remaining unchanged: the included WAVs are the retained inputs.

[SeamlessM4T v2 large](https://huggingface.co/facebook/seamless-m4t-v2-large) speech-to-text path only, BF16, 16 kHz mono, English target, greedy decode, 100 new tokens maximum. English reference never enters inference. Compare the local-language transcript **and** parallel English text before attributing differences to translation. Item 1531 has singular/plural differences in the source versions. Raw per-clip durations of inference include feature extraction and the first call can be cold. No listener scores or city-specific metrics.

## Text

The four general pairs each appear in Hindi, Urdu and a draft inspired by Hyderabad Dakhini. These are independently authored renderings rather than script conversions. The eight ritual pairs are only in Hindi. They test quotation, ordering, participant roles, terminology, frequency, scope, questions and interpretation. Do not pool denominators.

[Qwen3 4B Instruct 2507](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507) translated each prompt separately on CUDA in BF16, greedy, maximum 64 generated tokens. No example, option, identity or locale metadata in the translation prompt. The [English DeBERTa NLI model](https://huggingface.co/cross-encoder/nli-deberta-v3-base) compared the translation with **both prepared candidates** for that topic in both directions. Float32 CUDA scores are ordered translation → option 1, option 1 → translation, then the same for option 2. Select only if generation finished and exactly one option scores at least 0.70 in both directions. The cutoff is a heuristic carried over from the [Bengali pilot](https://github.com/rbajaj5/assured-speech-translation/tree/6cf5f4b04d248b61833b7444ef42becd319f44e5/semantic), not calibrated or preregistered. Unlike that pilot this is closed-choice retrieval, not an English readback check. The correct index is used only after selection. Entailment scores do not measure faithfulness to the original language. A lost negation can produce a confident choice of the opposite option.

## Timing

The [scalar and CUDA schedulers](replay.py) adapt the [earlier playback experiment](https://github.com/rbajaj5/assured-speech-translation/blob/6cf5f4b04d248b61833b7444ef42becd319f44e5/regional/replay.py). Seed 281226. Each topic has 1,024 matched draws, alternating which version is initial. Identical timing draws across policies and across tracks for the same topic. The controller does not use the gold labels or future publication times.

- Half the schedules in expectation receive a revision issued 500–6,500 ms after the original. Notice lag: 50–900 ms; 5% notice loss. Replacement loss: 5% routine, 100% in the outage test. The initial payload is always available.
- A version is ready after the slower of two simulated 800 ms branches, each with an independent 0–2,400 ms added delay. These are **synthetic times**, not measured speech or translation latencies.
- Both policies wait 1,200 ms after readiness and release at most one accepted option by 9,500 ms. A tie favors the update. The queue vetoes an initial option once a notice or replacement arrives, even if the replacement fails verification. It does not revise the translation.
- Mutually exclusive outcomes: silence; stale initial release after issue; initial release revised later; current wrong option; current intended option. A stale release may also be linguistically wrong; staleness takes precedence. Paired changes compare the same draw under both policies.

20 pairs × 1,024 schedules × 2 delay profiles × 2 policies = 81,920 GPU outcomes and release times checked against a separate scalar implementation. Replaying an error many times cannot establish a regional performance difference. Reassess with local reviewers before extending to real conversations.

## Commands

Run from the repository root with assertions enabled. Saved-evidence audit (standard Python only):

```shell
python -X utf8 -m unittest -v test_lab
python -X utf8 replay.py
python -X utf8 report.py
python -X utf8 coverage.py
```

The report commands regenerate the tables from saved inputs. For new GPU runs use an isolated Python environment with a CUDA-compatible PyTorch and the libraries listed below. The recorded environment was Windows, Python 3.12, RTX 5070 Ti Laptop, PyTorch 2.12.0.dev20260408+cu128, Transformers 5.3.0, NumPy 2.4.2, SciPy 1.17.1, SentencePiece 0.2.1, requests 2.33.1, huggingface_hub 1.6.0 and safetensors 0.7.0. The pinned weights are **not included**. Fetch only if needed; allow about 19 GB of disk space. Run one step at a time on an idle GPU. Check the model cards, particularly SeamlessM4T's noncommercial terms.

```shell
python inference.py --fetch
hf download facebook/seamless-m4t-v2-large --revision 5f8cc790b19fc3f67a61c105133b20b34e3dcb76 --include "*.json" "*.model" "*.safetensors" --local-dir models/seamless
python -X utf8 inference.py --out private/new
python -X utf8 replay.py --folder private/new --cuda
python -X utf8 replay.py --folder private/new
python -X utf8 speech.py --out private/new/speech.json
```

Use `speech.py --collect --data private/fleurs` only to refresh source files. For a new link snapshot use `catalogue.py hyderabad`, `catalogue.py awadhi`, `catalogue.py braj`, `bulletins.py`, `countries.py`, then `coverage.py` in a disposable checkout. These are network jobs and will change snapshot files. Check any new links before merging. Regenerate tests when the snapshot changes. No automated publishing, voice cloning or identity tracking.
