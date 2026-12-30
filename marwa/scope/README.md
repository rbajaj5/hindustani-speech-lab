# Can we recover the ten deferred answers?

**All ten were recovered.** On the 32 sentences we used to develop the rules, correct choices rose from 14 to 24. All eight cases with two unsuitable options stayed unanswered.

**On the final independent test, the revised method added five correct choices and no new false positives.** It repeated one error from the previous method. Both changed a bus station into a train station. Seven answerable cases stayed unresolved.

[All 276 decisions](validation/decisions.csv) · [First test and error](decisions.csv) · [First plan](PLAN.md) · [Revised plan](validation/PLAN.md) · [Previous study](../contrast/README.md)

| Set | Answerable | Previous correct | Revised correct | Wrong before → after | Revised abstentions |
|---|---:|---:|---:|---:|---:|
| Ten target deferrals, now development data | 24 | 14 | 24 | 0 → 0 | 8 |
| First new test, subsequently used for revision | 24 | 15 | 19 | 0 → 0 | 13 |
| **Second new test, held out for the revision** | **24** | **12** | **17** | **1 → 1** | **14** |
| Older regression cases | 137 | 129 | 131 | 0 → 0 | 49 |

The task is to choose one of two prepared English translations of written Hindi or abstain. A false positive is any incorrect release, including a choice where neither option fits. Each new test had eight such controls. The first frozen rule did introduce a false positive on the first test. We preserved that run and report it separately below. The summary compares the policy before this experiment with the revised rule.

## Independent test of the revision

We [froze the revision](https://github.com/rbajaj5/hindustani-speech-lab/commit/da55e759687a7f08f9cb75892523e83853aab991) before opening the [second set](validation/unseen.json). It includes eight new sentence constructions with 16 Romanized and 16 Devanagari Hindi inputs. The four cases in each family include three answerable ones and one with no valid English choice.

| Construction | Previous correct | Revised correct |
|---|---:|---:|
| Origins and destinations | 1 | 3 |
| Attempting an action | 2 | 3 |
| Matching pairs with “respectively” | 0 | 0 |
| Seeing or hearing someone act | 2 | 2 |
| Readiness | 2 | 2 |
| Stopping an activity | 2 | 2 |
| Getting an opportunity | 2 | 3 |
| Asking whether anyone did something | 1 | 2 |

The new correct choices were rows 2, 4, 8, 25 and 31. They distinguished direction of travel, who tried to keep time, a first opportunity and who asked a question. The largest gap was matching two pairs with *क्रमशः* (“respectively”). All three valid choices in this family were withheld.

The first rule would have answered 18 correctly on this set with the same error. The revision withheld one additional correct choice on row 30, which asks if anyone heard the kirtan. The conservative check has a coverage cost.

**The inherited error is row 3.** The source says the two rāgīs came from the bus station to the gurdwara. One option substituted the train station. The other reversed the journey and changed when it happened. Both the baseline and revision chose the train station. After seeing the result, we tested a [station-type veto](validation/station.py) on the archived choices. It withheld only this error and kept all 191 correct choices. It cannot choose a replacement. This is a post-test diagnostic without independent validation. The headline scores retain the error.

## What recovered the ten?

We used the [last 32 cases](../contrast/unseen.json) as development data. We inspected the text and scores before choosing the thresholds and language checks. We preserved the previous 14 answers. The new decisions came from two rules.

| New decisions | Cases | Evidence |
|---|---|---|
| Three quantity bounds | 5, 7, 8 | One choice preserved the complete lower or upper bound, the quantity and other recognized details. Both earlier candidate checks agreed. |
| Seven other answers | 3, 13, 17, 22, 27, 29, 32 | The new ranking agreed with translation scores in both directions, the menu and at least one earlier translation or candidate check. |

**A bound can reverse a sentence.** In row 8, *adhik se adhik chhah* means “at most six.” The earlier menu preferred “at least six.” The [language checks](meaning.py) now interpret the entire bound before looking at individual comparison words. Both earlier candidate checks favored the correct reading. We also verify that the number survives, so a phrase like “at most two” cannot replace “at most four.”

**Timing prevented wrong releases.** In row 4 a microphone failed just as the rāgīs were about to sing. One choice said the microphone started working, the other said they had finished singing. Neither was released. In row 11 the kirtan began late because of traffic. The choices changed the cause to fog or the start time to early. The model favored “early” even though *der se* means “late.” Both choices stayed withheld.

### What did highlighting contribute?

We marked the words left after removing the common prefix and suffix from the two English choices. Each GPU prompt showed the complete Hindi and one marked English candidate. For instance, the two marked phrases in row 17 are “separately” and “together.” We asked two questions per option and reversed the order of the answer labels for each.

The scores show a strong tendency to reject marked wording. On six of the seven development recoveries using ranks, both average log odds for the correct English were negative. We therefore used the scores only to compare the options. All 28 individual comparisons on those seven examples preferred the correct option, including both label orders. A wrong alternative can still score higher than another wrong alternative.

The [frozen rule](policy.py) requires both comparisons to favor the same option by at least one nat each on average. It also requires the two translation directions to agree, mean menu support of at least 0.55 and separate corroboration. The bound rule works independently. These signals share model weights and can share errors.

### Does ranking improve the decisions?

Across the original 244 cases, dropping the ranking requirement gave exactly the first rule's choices. On the second test, dropping it from the first rule gave 19 correct and one wrong, compared with 18 correct and one wrong for that rule with ranking. There is **no demonstrated benefit from requiring the extra ranking step** on these data. Ranking alone as the fallback gave 23 correct and five wrong on the development set and 22 correct and seven wrong on the second test. These comparisons preserve earlier choices.

The checks use the same language model and can make correlated errors. The revised rule has a partial vocabulary and cannot resolve all timing, role or scope ambiguities. The results apply to these authored written cases. They do not evaluate live performance, speech recognition or unrestricted translation.

## The first fresh test found a false positive

We [fixed the first policy](https://github.com/rbajaj5/hindustani-speech-lab/commit/bc8366f5b9364c1d59d34c678bd3698ebe6e868f) before opening the first new test. The earlier method had 15 correct releases on these 32 inputs. The first revision added four correct choices and **one wrong choice**. We [archived the first run](https://github.com/rbajaj5/hindustani-speech-lab/commit/45ebc12e959d4c2c95aec8a2abff82e6cad68fc7) before changing the rule.

In row 17 so many people came to hear kirtan that the **large hall** filled up. One candidate changed the hall to a small one. The other said that attendance was low and the hall was half empty. Neither should have been released, but the first method chose the small hall. Two generated translations retained “large hall.” Neither candidate had a unique entailment match from any of the three translations. Relative model preferences still favored the first one.

After seeing that error we treated this set as additional development data. The [revised rule](validation/policy.py) checks the size words, withholds repeated bounds that the first parser may collapse, and tightens corroboration for a new ranked choice. When no blind translation uniquely supports it, both directional likelihood margins must reach ln(2) nats per token, or the menu must give at least 0.90 support and both earlier candidate checks must prefer it. The hall example fails both the size and corroboration tests. We retained all four new correct choices.

| First test construction | Correct before | Correct after revision |
|---|---:|---:|
| Prior completion | 2 | 2 |
| Time to complete an action | 2 | 3 |
| Having someone do something | 0 | 1 |
| Possession | 3 | 3 |
| Degree and result | 3 | 3 |
| Alternating actions | 1 | 2 |
| Joint suggestions | 1 | 2 |
| “Besides” and other additions | 3 | 3 |

The gains distinguished the first shabad from the second, having a harmonium repaired from repairing it personally, a sarangi from a flute, and joining in from listening. The suggestion cases keep “Why don’t we” in both English options. They test the details of a proposal more directly than recognition of a suggestion.

## Reproduce and audit

From the lab root, replay the revised policy and the archived first result with the standard library.

```sh
python -X utf8 -m marwa.scope.validation.report
python -X utf8 -m marwa.scope.report
python -X utf8 -m unittest -v marwa.scope.test_scope marwa.scope.validation.test_validation
```

In [the combined CSV](validation/decisions.csv), `contrast` is the 32-case development set, `scope` is the first fresh test, and `validation` is the independent second test. Rows start at 1 within each set. Options are 0 and 1. Blank targets mean neither choice fits. Blank predictions mean abstentions. The columns `previous`, `first` and `revised` show the pre-experiment policy, the first frozen rule and the revision. The outcome and released English refer to the revision. The final column `posthoc_station_veto` is diagnostic only. In the [first archive](decisions.csv), `final` refers to the first frozen rule. Its row 17 error remains visible.

We used an NVIDIA GeForce RTX 5070 Ti Laptop GPU with CUDA 12.8, Qwen3-4B-Instruct-2507 and DeBERTa. We reused all prior evidence and added [552 focused judgments](dev.json) on all 69 earlier deferrals. Each new 32-case test generated 96 translations with entailment checks, 192 menu orderings, translation likelihoods and 768 candidate judgments. Each English option received four ordinary judgments, four with the earlier glossary and four highlighting the differing words.

| GPU evidence | First test | Second test |
|---|---|---|
| Translations, entailment, menus | [First translations](translations.json) | [Second translations](validation/translations.json) |
| Translation likelihoods | [First scores](likelihood.json) | [Second scores](validation/likelihood.json) |
| Candidate checks | [First judgments](checks.json) | [Second judgments](validation/checks.json) |

The CPU replay checks input alignment, model hashes, the two frozen plans and invariance to swapping the English options with their corresponding evidence. For new GPU runs, use the [lab environment](../../METHODS.md#commands), cached weights and separate empty output directories. The second replay compares new validation evidence against the original archive of 244 cases.

```sh
python -c "from pathlib import Path; Path('private/scope/validation').mkdir(parents=True)"
python -X utf8 -m marwa.scope.gpu --models models --out private/scope/dev.json
python -X utf8 -m marwa.scope.fresh translations --models models --out private/scope/translations.json
python -X utf8 -m marwa.scope.fresh likelihood --models models --out private/scope/likelihood.json
python -X utf8 -m marwa.scope.fresh checks --models models --out private/scope/checks.json
python -X utf8 -m marwa.scope.report --directory private/scope --csv private/scope/decisions.csv
python -X utf8 -m marwa.scope.validation.fresh translations --models models --out private/scope/validation/translations.json
python -X utf8 -m marwa.scope.validation.fresh likelihood --models models --out private/scope/validation/likelihood.json
python -X utf8 -m marwa.scope.validation.fresh checks --models models --out private/scope/validation/checks.json
python -X utf8 -m marwa.scope.validation.report --directory private/scope/validation --csv private/scope/validation/decisions.csv
```
