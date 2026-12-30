# What could we recover from the 27 abstentions?

[Next experiment](../transfer/README.md) · The follow-up recovered all 14 answerable kirtan abstentions and tested the revised method on eight new sentence patterns.

**All 19 that had a valid answer.** On the [previous 32 cases across eight sentence patterns](../recovery/unseen.json), the earlier method answered five correctly and withheld 27. The new method kept the five, recovered 19 and withheld the eight where neither English choice fit. Those 32 sentences are now development data.

**On a fresh test about rāgīs performing kirtan at gurdwaras, correct answers rose from 6 to 10 out of 24 answerable cases.** The system withheld 14 answerable cases and all eight where neither choice fit. We observed zero false positives. The small, related set of examples leaves future error rates uncertain.

[Every decision](decisions.csv) · [Fresh Hindi cases](unseen.json) · [Plan frozen before the fresh test](PLAN.md) · [Selection code](policy.py) · [Previous study](../recovery/README.md)

## Results

Each input is written Hindi with two prepared English sentences. The system can pick either or abstain. A false positive is any wrong release, including picking either candidate when neither fits. Coverage below counts correct releases among answerable cases. All prior releases were retained.

| Set | Inputs | Neither fits | Previous correct | Now correct | Coverage | False positives | Abstentions |
|---|---:|---:|---:|---:|---:|---:|---:|
| Previously unseen patterns, now development | 32 | 8 | 5 | 24 | 24/24 | 0 | 8 |
| Earlier Marwa and challenge cases | 56 | 12 | 36 | 42 | 42/44 | 0 | 14 |
| Time and daily routine | 16 | 4 | 5 | 9 | 9/12 | 0 | 7 |
| Sleep, feedback and altitude | 12 | 3 | 5 | 5 | 5/9 | 0 | 7 |
| **Fresh kirtan test** | **32** | **8** | **6** | **10** | **10/24** | **0** | **22** |

### What changed on the 27

For each choice we measured how well Qwen predicts the English given the Hindi, then the original Hindi given that English. Each candidate is scored independently. A new release normally requires lower average token loss in both directions, support in a separate menu with a neither option, and exactly one match on the [bilingual checks](meaning.py). Those checks compare selected words, roles and constructions. This recovered **18** cases. The [plan](PLAN.md) records the cutoffs, which we chose after inspecting development data.

The **19th** was *Aman ne kise Marwa sikhaaya?* Both likelihood scores favored “Who taught Aman Marwa?” The Hindi asks whom Aman taught. A second rule for explicitly marked who/whom questions accepted “Who did Aman teach Marwa to?” The role check allowed only that choice and two of three translations supported it in both directions of the entailment check. The third reversed the roles. The translations use the same model and can repeat the same mistake.

The eight remaining rows each have two unsuitable choices. For example, *Radha ne kise Yaman sikhaaya?* asks whom Radha taught Yaman. One choice makes Radha the student and the other changes Yaman to Marwa.

### What transferred to kirtan

A separate author prepared eight families of four cases each, half in Devanagari and half in Romanized Hindi. Fifteen inputs explicitly mention a gurdwara. The rest cover related performers, shabads, instruments and events. We fixed the [policy and test digest](https://github.com/rbajaj5/hindustani-speech-lab/commit/2c7f8393af371fce1e036aa5322f2c33bfaaeef0) before the policy developer opened the examples. We kept the labels and decision rules unchanged after that point.

| Fresh row | New correct choice |
|---|---|
| 6 | Two ragis performed kirtan at each of the two gurdwaras. |
| 13 | Two ragis were invited to perform kirtan at the gurdwara. |
| 16 | Both ragis were honored before the kirtan. |
| 30 | The morning kirtan was ten minutes shorter than the evening kirtan. |

No releases covered quantity questions or the contrast between restricting time and restricting place. For instance, “only on Sundays” and “only at this gurdwara” both led to abstentions. Counts are also sensitive to phrasing. In row 3, “later” could modify either action in the first distractor. The label assumes it modifies playing the tabla. Both policies deferred. Row 12 allows “in time” for “on time,” and row 13 reads an invitation for kirtan as an invitation to perform.

### Why keep both checks?

These comparisons keep every previous release and change only the fallback. Each cell gives **correct / wrong** across 32 cases. The rest were withheld.

| Fallback | Development | Fresh kirtan |
|---|---:|---:|
| None | 5 / 0 | 6 / 0 |
| Unique bilingual match alone | 24 / 0 | 10 / 1 |
| Bidirectional scores alone | 23 / 6 | 22 / 5 |
| Bidirectional scores plus menu | 23 / 0 | 21 / 1 |
| Frozen policy | 24 / 0 | 10 / 0 |

The bilingual checks alone solved the development set. The GPU evidence helped avoid a fresh error. On row 26 the Hindi asks how many gurdwaras the two rāgīs performed at. The words alone favored a question about how many rāgīs performed. The likelihoods disagreed, so the system deferred. Conversely, on row 32 the model and menu preferred “five minutes longer” for “fifteen minutes longer.” The bilingual check blocked it.

The vocabulary is partial. It can miss unfamiliar words and changes in who did what, and it can reject good paraphrases. Row 6's reverse margin was only 0.0071 nats per token, so small numerical differences may change that choice. This measures selection among prepared translations. It does not establish the quality of unrestricted translation, speech recognition, raga identification or live performance analysis.

## Reproduce and audit

From the repository root, the standard library can verify and replay the archived scores.

```sh
python -X utf8 -m marwa.kirtan.report
python -X utf8 -m unittest -v marwa.kirtan.test_kirtan
```

We ran Qwen3-4B-Instruct-2507 on an NVIDIA GeForce RTX 5070 Ti Laptop GPU with CUDA 12.8. The [development run](dev.json) scored 626 unique prompt and response pairs for the 116 earlier cases and reused [their prior translations and menus](../recovery/). The [fresh baseline](fresh_baseline.json) generated 96 translations, evaluated 192 menus and checked entailment with DeBERTa. The [fresh scoring run](fresh.json) scored 191 unique pairs. The counts include blank-source controls, which never affect decisions. GPU output records model revisions, weight hashes and software versions. The CPU applies the policy and verifies the same choices after reindexing both options and the six real menus.

To rerun inference, use the [lab environment and cached models](../../METHODS.md#commands) and a new output directory. Run sequentially from the lab root.

```sh
python -c "from pathlib import Path; Path('private/kirtan').mkdir(parents=True)"
python -X utf8 -m marwa.kirtan.likelihood --models models --out private/kirtan/dev.json
python -X utf8 -m marwa.kirtan.baseline --models models --out private/kirtan/fresh_baseline.json
python -X utf8 -m marwa.kirtan.likelihood --fresh --models models --out private/kirtan/fresh.json
python -X utf8 -m marwa.kirtan.report --directory private/kirtan --csv private/kirtan/decisions.csv
```

In [decisions.csv](decisions.csv), `heldout` refers to the old development rows and `kirtan` to the new test. Rows start at 1 within each set. Options are indexed 0 and 1. A blank target means neither fits. A blank prediction means abstention. Positive gaps favor option 0. Each witness count gives how many of the three completed translations uniquely supported that option at the earlier 0.70 entailment threshold in both directions.
