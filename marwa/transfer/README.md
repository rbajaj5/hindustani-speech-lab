# Can we recover the 14 deferred kirtan answers?

[Next experiment](../contrast/README.md) · The nine remaining answers were recovered. On a separate set of eight new sentence patterns, both methods answered 14 of 24 answerable cases correctly.

**Yes, on the examples used to develop the rules.** The earlier method chose 10 of the 24 valid answers. The revised method recovered all 14 remaining answers and continued to abstain on all eight cases with no suitable English choice. **On 32 fresh sentences**, correct choices rose from 12 to 15. Nine answerable cases remain unresolved.

[All 180 decisions](decisions.csv) · [Frozen plan](PLAN.md) · [Fresh Hindi sentences](unseen.json) · [Rules](policy.py) · [Previous results](../kirtan/README.md)

| Written Hindi cases | Inputs | Neither fits | Previous correct | Now correct | Answerable coverage | Wrong | Abstained |
|---|---:|---:|---:|---:|---:|---:|---:|
| Rāgīs and kirtan, now development data | 32 | 8 | 10 | 24 | 24/24 | 0 | 8 |
| **New sentence patterns** | **32** | **8** | **12** | **15** | **15/24** | **0** | **17** |
| Earlier sentence patterns | 32 | 8 | 24 | 24 | 24/24 | 0 | 8 |
| Marwa and challenge cases | 56 | 12 | 42 | 42 | 42/44 | 0 | 14 |
| Time and daily routine | 16 | 4 | 9 | 9 | 9/12 | 0 | 7 |
| Sleep, feedback and altitude | 12 | 3 | 5 | 6 | 6/9 | 0 | 6 |

Any incorrect release counts as a false positive, including selecting an option when neither fits. The final policy chose correctly 120 times and withheld 60 answers, including all 43 cases with no valid option. Zero observed errors in these related, authored cases gives no guarantee on future inputs. This experiment selects between two prepared English alternatives or abstains. It does not evaluate live singing, audio recognition or unrestricted translation.

## How the 14 were recovered

The [earlier cases](../kirtan/unseen.json) became development data once we inspected the errors. We kept every earlier selection and ran a new check on the two English candidates separately. Each GPU prompt sees the Hindi and one candidate. We ask about fidelity and about translation errors, reversing the two answer labels for each question. Agreement between the prompts is useful evidence, although both use the same Qwen weights.

| Recovery path | Added | What determined the choice |
|---|---:|---|
| Candidate checks, menu and translation scores | 11 | Both directions of translation favored the same candidate. It also passed the checks on words, quantities and grammatical roles. |
| Focus or comparison | 2 | The likelihoods were weak or disagreed. The candidate checks and menu supported the only option that matched the marked contrast. |
| Question word | 1 | The question asked for a place. Two-way likelihoods and the question words in the generated translations supported the place reading. |

Three examples show why the distinctions matter.

- **Row 14** asks *kis gurdware*, meaning “which gurdwara.” The menu gave 66.6% support to “which ragis.” The previous translations preserved the question about a place even when they confused rāgīs with ragas. We used them to check the type of answer being requested. The released English came from the prepared options.
- **Rows 21 and 22** use nearly identical words. Restricting performances to Sundays at a particular gurdwara differs from restricting the venue on Sundays. The check follows *sirf* to the day or the place it modifies.
- **Row 32** means fifteen minutes longer. The choices say fifteen minutes less and five minutes longer. Matching both magnitude and direction correctly rules them both out.

The new candidate scores on their own, used after the previous selector, reached 23 correct and zero wrong in the 32 development cases. That same fallback introduced four errors on the 116 earlier cases. The full policy preserved the 80 earlier correct choices, added one on the research set and made no incorrect releases there. [See all choices and diagnostic scores](decisions.csv).

## How well did the rules transfer?

A separate author prepared 32 new sentences, with four examples in each of eight families. Sixteen use Devanagari and sixteen use Romanized Hindi. Twenty-seven explicitly mention a gurdwara. We [committed the decision rules and test digest](https://github.com/rbajaj5/hindustani-speech-lab/commit/015f00363d3c3eb1fa70b2c3a03a899fe4452568) before the policy developer opened the examples. We made no changes to the rules after seeing the test.

| New construction | Previous correct | Now correct | Answerable but withheld |
|---|---:|---:|---:|
| Phrases with “without” | 2 | 2 | 1 |
| Embedded questions | 1 | 2 | 1 |
| A subset of a group | 2 | 3 | 0 |
| Purpose clauses | 1 | 2 | 1 |
| Questions offering alternatives | 0 | 0 | 3 |
| Reciprocal actions | 3 | 3 | 0 |
| Substitutions | 1 | 1 | 2 |
| Possibility | 2 | 2 | 1 |

Each family has three valid choices and one case with neither option valid. The three fresh recoveries were identifying **which gurdwara** inside a longer question (row 6), identifying that **only one of the two** rāgīs played tabla (row 11), and understanding that the rāgīs repeated a shabad **so the children could sing along** (row 15). These are new sentence constructions that share vocabulary and contrasts with the development examples.

The tradeoff is visible in the fresh results. Using only the new candidate scores after retaining previous choices would have given 23 correct answers and one error. On row 29 both prompts preferred Saturday for *ravivaar* (Sunday). The full method withheld the answer. It can also reject good translations. In row 4 the [partial vocabulary](slots.py) recognizes the English negative “without” but misses Hindi *बिना*. All three answerable questions offering alternatives remained unresolved.

## Reproduction

We used an NVIDIA GeForce RTX 5070 Ti Laptop GPU with CUDA 12.8. [Qwen3-4B-Instruct-2507](fidelity.py) scored both candidates separately in four prompt variants, giving [1,184 checks for the earlier 148 cases](dev.json) and [256 checks for the 32 new ones](fidelity.json). We reused the earlier translations, menus and likelihoods for the 148 cases. On the fresh test the [earlier runners](fresh.py) generated [96 translations with DeBERTa entailment scores and 192 menus](translations.json) and [translation losses in both directions](likelihood.json). The selection rules and audits run on CPU.

From the lab root, replay the published evidence with the Python standard library.

```sh
python -X utf8 -m marwa.transfer.report
python -X utf8 -m unittest -v marwa.transfer.test_transfer
```

For new GPU runs use the [lab environment and cached weights](../../METHODS.md#commands). Run sequentially with a new output directory.

```sh
python -c "from pathlib import Path; Path('private/transfer').mkdir(parents=True)"
python -X utf8 -m marwa.transfer.fidelity --models models --out private/transfer/dev.json
python -X utf8 -m marwa.transfer.fresh translations --models models --out private/transfer/translations.json
python -X utf8 -m marwa.transfer.fresh likelihood --models models --out private/transfer/likelihood.json
python -X utf8 -m marwa.transfer.fresh fidelity --models models --out private/transfer/fidelity.json
python -X utf8 -m marwa.transfer.report --directory private/transfer --csv private/transfer/decisions.csv
```

The [replay](report.py) checks input alignment, model revisions, weights, code and the frozen test digest. Reindexing the options, translation scores, menu permutations and new checks must preserve every decision. This tests the selection code using saved GPU evidence.

In the CSV, `kirtan` identifies the 32 development cases, `transfer` identifies the new test, and `heldout` is an older dataset name. Row numbers start at 1 within each set. Choices are 0 or 1. A blank target means neither option fits. A blank selection means abstention. The `slots` columns test partial linguistic compatibility. The `check` columns are mean log odds of accepting each candidate over the two label orders. Positive `en_gap` and `hi_gap` values favor option 0. The three menu means include neither as an explicit alternative.
