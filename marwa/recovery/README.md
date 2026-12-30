# Can a change of script recover the last four answers?

[Follow-up on the 27 abstentions](../kirtan/README.md) · The next experiment recovered the 19 answerable cases, withheld the eight with no valid choice and tested the frozen rules on new kirtan examples.

**Yes on the 16 original prompts.** Keeping the 12 previous choices and translating the four deferred sentences in the other script produced four more correct choices. On 32 new examples with different sentence structures, the frozen policy chose only **five** answers. All five were correct.

[Every decision](decisions.csv) · [Frozen plan](PRECOMMIT.md) · [Unseen examples](unseen.json) · [Solar time, auditory feedback and altitude](TIME.md) · [Earlier results](../RETRY.md)

## What changed

The earlier model sometimes moved “only” from the singer to the raga. It also left a verb at the end of an English statement or omitted part of a quoted name. We kept the [earlier verifier](../anchors.py) and gave it a fresh GPU translation from a second spelling of the Hindi. A dictionary converts individual words between Roman and Devanagari scripts. Conversion must round-trip to the normalized source. The checks for the verb, focus, names, question type, English wording and two-way entailment still use the original source.

| Previously deferred source | What the new translation preserved |
|---|---|
| क्या सिर्फ़ मीरा मारवा गाती है? | Is Meera the only one who sings Marwa? |
| क्या सिर्फ़ मीरा राग मारवा गाती है? | Is Meera the only one who sings Raag Marwa? |
| Meera Raag Marwa gaati hai. | Meera sings Raag Marwa. |
| ‘Meera Raag Marwa gaati hai’ se aapka kya matlab hai? | What do you mean by ‘Meera sings Raag Marwa’? |

The runner generated these translations afresh without consulting another row's output. **All four alternate spellings had appeared in the original experiment.** This is a useful recovery technique for known constructions and weak evidence of generalization. As in the earlier study, the system releases one of two prepared English sentences. We count any incorrect choice and any release when neither option fits as a false positive. A withheld wrong translation is an abstention.

## Results

| Set | Inputs | Neither valid | Earlier correct | Now correct | Wrong | Abstained |
|---|---:|---:|---:|---:|---:|---:|
| Original Marwa | 16 | 0 | 12 | 16 | 0 | 0 |
| Earlier additional cases | 40 | 12 | 15 | 20 | 0 | 20 |
| New sentence patterns | 32 | 8 | 0 | 5 | 0 | 27 |
| Later time examples | 16 | 4 | 0 | 5 | 0 | 11 |
| Later research examples | 12 | 3 | 0 | 5 | 0 | 7 |

[Known GPU outputs](known.json) · [Unseen GPU outputs](heldout.json) · [Time outputs](time.json) · [Research outputs](research.json)

The earlier 56 inputs are development data. Their 27 releases survived. Nine previously withheld answers passed the script retry. **None of the 32 new sentences matched the old grammar**, so the script retry could not address those. We used the separate check below. Of 24 answerable unseen inputs, 5 passed and 19 were withheld. The other 8 had no valid answer and were all withheld.

| Unseen pattern, four cases each | Correct / answerable | Withheld, including neither |
|---|---:|---:|
| Event order | 1 / 3 | 3 |
| Teacher versus student | 0 / 3 | 4 |
| Polite request | 2 / 3 | 2 |
| Conditions | 2 / 3 | 2 |
| Indirect report | 0 / 3 | 4 |
| Practice obligation | 0 / 3 | 4 |
| Ongoing duration | 0 / 3 | 4 |
| Focus with a recipient | 0 / 3 | 4 |

For *Aman ne kise Marwa sikhaaya?*, one generation asked whom Aman taught. Another asked who taught Aman. The verifier deferred. It also lost some good translations. Both generations correctly described Dev playing the tabla since morning, but the bilingual check gave the correct answer a mean score of only 0.64.

## How the unseen test worked

A separate AI agent wrote and hashed the 32 test cases. We recorded the [policy commit](https://github.com/rbajaj5/hindustani-speech-lab/commit/a716cc39a65e8c7517e5123aaedb83a4b357b581) locally before opening those examples. A second review checked the labels. Some vocabulary recurs, and the last family extends the earlier *sirf* contrast with a third role. These are related authored prompts, with no claim of independence or natural speech coverage.

For sentences outside the prior grammar, Qwen translated each Hindi input with two different prompts, both blind to the alternatives. It separately judged two translations plus “neither” in all six display orders. The [selector](selection.py) requires an average score of 0.80 for an option after mapping letter scores back to the choices. Both translations must finish and support it at 0.70 or above in both DeBERTa directions. At least one must exclude the competitor or match the normalized wording. The same model provides multiple views, so errors can be correlated.

* The bilingual vote alone got 10 correct on the unseen set but made one wrong release on the earlier 56, choosing Meera for a sentence about Neelam. We kept the more conservative rule. A different check using the worst display order got four correct on the unseen set.
* Across all four sets we replaced one translation at a time with each invalid candidate and forced perfect entailment scores for that candidate. **0 of 481** substitutions released the injected error. Other channels and votes stayed fixed. These offline substitutions test single failures and include cases that an earlier pass already resolved. They are separate from the GPU trials.
* The two later supplements were motivated by follow-up questions. They are outside the sealed set. Read the [research note](TIME.md) for the linguistic and biological distinctions.

Zero observed errors at this coverage does not guarantee zero future errors. The five successful unseen choices cover only three families.

## Reproduce

Run from the lab root. The standard-library replay checks the evidence and displays the counts. The tests additionally check the CSV, the holdout digest, round trips, retention of old answers and the need for the new evidence.

```sh
python -X utf8 -m marwa.recovery.report
python -X utf8 -m unittest -v marwa.recovery.test_recovery
```

The [GPU runner](run.py) used an RTX 5070 Ti Laptop GPU, cached Qwen3-4B-Instruct-2507 and DeBERTa weights, and the [lab environment](../../METHODS.md#commands). It made 281 fresh translations and evaluated 696 menus. The 56 prior base and marked generations were reused verbatim for the paired comparison. The other sets have fresh base, marked and general translations. CPU code performs the final comparisons. Use a new directory and run sequentially.

```sh
python -c "from pathlib import Path; Path('private/recovery').mkdir(parents=True)"
python -X utf8 -m marwa.recovery.run --models models --out private/recovery/known.json
python -X utf8 -m marwa.recovery.run --models models --unseen --out private/recovery/heldout.json
python -X utf8 -m marwa.recovery.time_cases --models models --out private/recovery/time.json
python -X utf8 -m marwa.recovery.research_cases --models models --out private/recovery/research.json
python -X utf8 -m marwa.recovery.report --directory private/recovery --csv private/recovery/decisions.csv
```

The GPU records store the translations and raw scores. The [report](report.py) joins the expected labels at evaluation. Blank targets in the CSV mean neither answer fits. Blank choices mean abstention. Scores for each option are translation to option followed by option to translation. The three vote columns are means after reversing the six menu permutations.
