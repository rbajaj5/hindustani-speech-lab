# Can we recover the nine remaining answers?

[Next experiment](../scope/README.md) · The follow-up recovered the ten remaining answers, recorded a false positive on new sentences and tested a revision on a second independent set.

**Yes on the examples used to develop the method.** The revised checks recovered all nine deferred answers and withheld the eight cases with no valid choice. **The gain did not carry over to 32 fresh sentences.** Both methods answered the same 14 of 24 answerable cases. Neither released a wrong answer.

[Decisions for all 212 inputs](decisions.csv) · [Fresh sentences](unseen.json) · [Frozen plan](PLAN.md) · [Selection rule](policy.py) · [Earlier study](../transfer/README.md)

| Written Hindi cases | Inputs | Neither fits | Previous correct | Now correct | Answerable coverage | Wrong | Abstained |
|---|---:|---:|---:|---:|---:|---:|---:|
| Previous transfer test, now development data | 32 | 8 | 15 | 24 | 24/24 | 0 | 8 |
| **New sentence patterns** | **32** | **8** | **14** | **14** | **14/24** | **0** | **18** |
| Older regression cases | 148 | 35 | 105 | 105 | 105/113 | 0 | 43 |

Every incorrect selection counts as a false positive, including choosing either option when neither fits. The full method kept all prior releases. Across 212 written cases it made 143 correct selections, withheld all 51 pairs with no valid option and deferred 18 answerable cases. These overlapping topics and small, authored sets cannot establish a zero error rate on future inputs.

## Why the glossary mattered

The previous policy withheld 17 of the 32 cases in [the earlier test](../transfer/unseen.json). After inspecting them we treated that set as development data. We used only words in the Hindi sentence to construct a short [glossary](hints.py). Each GPU judgment saw one English option at a time. The model was never shown the answer key. The [alignment checks](alignment.py) independently compared selected quantities, days, question words and which item replaced which.

| Development example | Decision |
|---|---|
| *teen ki jagah do* | Two instead of three. The words on either side of “instead of” have the opposite order in Hindi. |
| *chhah baje … ya saat baje* | Six or seven. Earlier checks endorsed both “six or seven” and “seven or eight.” Adding the glossary made one check reject the incorrect hours. |
| *ravivaar* | Sunday. Without the glossary, both model judgments preferred Saturday. With *ravivaar = sunday*, both rejected Saturday. |
| *mangalvaar ki jagah budhvaar* | Wednesday instead of Tuesday. Neither option fit, so the method abstained. |

The nine additions cover one “without” phrase, one embedded question, one purpose clause, three questions with alternatives, two substitutions and one expression of possibility. The glossary made the difference in rows 20 and 29. With the same decision rules but ordinary prompts, seven of the nine were recovered. The other sentences also benefited from the revised selection rules.

### Why keep the other checks?

The glossary alone gave three incorrect releases on the 148 older cases. It reversed who taught whom, moved “only” from the recipient to the teacher and substituted Meera for Neelam. The full method rejected all three. On the 32 development cases it continued to reject all eight neither-valid pairs even when we separately forced the glossary scores to strongly favor each wrong option. This was a CPU stress test of one input to the rule. All other evidence stayed fixed.

For a new release the guided checks must agree on a candidate and at least one must reject the rival. The candidate also needs positive support from both ordinary checks and must outrank “neither” across six orderings of the menu. We require a match on known linguistic features. When both options match, the rule requires stronger support and explicit rejection of the rival. [Exact thresholds and comparisons](PLAN.md) were fixed before the new test.

## What happened on the fresh sentences?

A separate author prepared eight new constructions with 16 Romanized and 16 Devanagari Hindi inputs. We [froze the code and test digest](https://github.com/rbajaj5/hindustani-speech-lab/commit/b77823e32a88bfff305af12faa588756ec8ebc13) before the policy developer opened the file. Each construction has three answerable questions or statements and one pair with no acceptable translation.

| Fresh construction | Correct before and after | Answerable but deferred |
|---|---:|---:|
| Interrupted intentions | 2 | 1 |
| Lower and upper bounds | 0 | 3 |
| Causes | 3 | 0 |
| Confirmation questions | 2 | 1 |
| Preferences | 2 | 1 |
| Paired negation | 2 | 1 |
| Taking turns | 2 | 1 |
| Permission | 1 | 2 |

The fresh set uses familiar words in new sentence constructions. Some choices can be distinguished just by a number, instrument or time. For example, both English options in each confirmation question retain the tag, so those decisions alone cannot show that the model understands the Hindi particle *na*.

### What did the checks cost?

All comparisons keep prior releases and differ only in how they handle abstentions. Each cell gives **correct / wrong**. The rest were withheld.

| Fallback | Development (32) | Fresh (32) | Older cases (148) |
|---|---:|---:|---:|
| None | 15 / 0 | 14 / 0 | 105 / 0 |
| Guided judgments alone | 24 / 0 | 20 / 1 | 111 / 3 |
| New rules with ordinary judgments only | 22 / 0 | 14 / 0 | 105 / 0 |
| Full policy | 24 / 0 | 14 / 0 | 105 / 0 |

Using only the guided judgments would answer six more fresh cases correctly but would also choose a wrong option on row 4. The microphone cut out just as the rāgīs were **about to sing** the next shabad. The preferred English option said they had **finished singing** it. Neither option fit. The full policy withheld the answer.

The clearest missed opportunity was the three valid lower and upper bounds. The guided judgments got all three right, but the alignment checks did not understand the full phrases *kam se kam* (“at least”) and *adhik se adhik* (“at most”). The rules also missed a confirmation question and two permission cases that the guided judgments got right. We kept those misses in the fresh results.

## Audit and reproduce

The model selects prepared English sentences for written Hindi inputs. The results do not measure speech recognition, music or unrestricted translation. The checks share model weights. The glossary can miss unfamiliar spellings and can assign the wrong meaning to a word in context.

We used an NVIDIA GeForce RTX 5070 Ti Laptop GPU with CUDA 12.8 and the lab's pinned Qwen3-4B-Instruct-2507 and DeBERTa models. The [development run](dev.json) applied 480 new checks to all 60 older abstentions. Already released answers were retained. For the 32 fresh inputs the GPU generated [96 translations and 192 menus](translations.json), computed [candidate likelihoods](likelihood.json) and ran [512 candidate checks](checks.json). Each option has four ordinary judgments followed by four with the glossary. Both versions use two prompts and both orders of the answer labels. The response logits are stored in label order.

Run the offline replay from the repository root. It checks the archived inputs, frozen file hashes, model revisions, evidence alignment and invariance to reindexing both English options and the corresponding scores.

```sh
python -X utf8 -m marwa.contrast.report
python -X utf8 -m unittest -v marwa.contrast.test_contrast
```

A new GPU run needs the [lab environment and cached weights](../../METHODS.md#commands). Run sequentially in a new output directory.

```sh
python -c "from pathlib import Path; Path('private/contrast').mkdir(parents=True)"
python -X utf8 -m marwa.contrast.gpu --models models --out private/contrast/dev.json
python -X utf8 -m marwa.contrast.fresh translations --models models --out private/contrast/translations.json
python -X utf8 -m marwa.contrast.fresh likelihood --models models --out private/contrast/likelihood.json
python -X utf8 -m marwa.contrast.fresh checks --models models --out private/contrast/checks.json
python -X utf8 -m marwa.contrast.report --directory private/contrast --csv private/contrast/decisions.csv
```

In [decisions.csv](decisions.csv), `transfer` is the previous 32-case set and `contrast` is the fresh test. Rows start at 1 in each set. Options use indices 0 and 1. A blank target means neither option fits. A blank selection means abstention. Blank glossary scores mean the answer was already released in an earlier experiment. `plain` and `guided` columns show mean log odds of acceptance over the two label orders, with the final digit identifying the option. `guided_only` requires a preferred candidate with both guided scores at least 2 and higher than the rival’s. It omits the extra requirement that at least one rival score be negative. `no_gloss` uses the new selection rule with the ordinary judgments substituted for the guided ones.
