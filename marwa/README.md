# Raag Marwa · Does Meera sing only Marwa?

**[All ten remaining answers recovered](scope/README.md)**

After one false positive on the first new test, a revised rule added five correct choices on a second independent test. Correct choices rose from 12 to 17 out of 24. Both the previous and revised methods made the same station-type error. [Compare every decision](scope/validation/decisions.csv).

**[All nine remaining answers recovered, with no gain on fresh patterns](contrast/README.md)**

The glossary and revised language checks recovered the nine answerable deferrals. On 32 fresh cases, both methods selected the same 14 correct answers and withheld 18. No wrong answers were released in either set. [Inspect the comparison](contrast/decisions.csv).

**[All 14 remaining kirtan answers recovered](transfer/README.md)**

The method kept all eight correct abstentions. On 32 fresh sentences about rāgīs and kirtan, correct answers rose from 12 to 15 out of 24 answerable cases. Neither set had a wrong release. [GPU evidence and decisions](transfer/decisions.csv).

**[Of the 27 abstentions, 19 had a valid answer. All 19 were recovered.](kirtan/README.md)**

The other eight had no valid option. On a separate GPU test about rāgīs performing kirtan at gurdwaras, correct answers rose from 6 to 10 out of 24 answerable cases. Both sets had zero observed false positives. [Inspect the choices and abstentions](kirtan/decisions.csv).

**[Changing scripts recovered all four remaining answers](recovery/README.md)**

On 32 new sentences, the system selected five correct answers and withheld 27. [Inspect the decisions](recovery/decisions.csv) or read the [separate note on sunset, daily routines, vocal feedback and altitude](recovery/TIME.md).

**[GPU follow-up · 14 abstentions fell to 4](RETRY.md)**

The revised check kept both original choices and recovered ten more. All 12 agreed with the prepared readings. [Inspect each decision](decisions.csv), including the new tests where neither option fits. The original run is documented below.

“Meera sings Raag Marwa” became “Meera is going to Marwa” in one translation and “Meera sings a song of sorrow” in another. The verifier withheld both. It also withheld a question that preserved the intended meaning. Why?

This standalone Hindi text experiment uses 16 authored prompts and the [lab’s translation and verification methods](../METHODS.md#text). All inputs and results are separate from the Rig Veda study.

[Prompts and runner](study.py) · [All translations and scores](controls.json) · [Model versions and hashes](environment.json) · [Offline tests](test_study.py)

## What changes when one word moves?

Marwa, Puriya and Sohini share notes. Emphasis and melodic movement help listeners distinguish them, as the [NCPA and University of Amsterdam’s Marva entry](https://autrimncpa.wordpress.com/marva/) explains. That observation inspired a test of how much meaning depends on where a word appears. All inputs are written Hindi. There is no recording or measured vocal stress.

| Same words in a different order | Intended question |
|---|---|
| क्या मीरा **सिर्फ़ राग मारवा** गाती है? | Does Meera sing **only Raag Marwa**? |
| क्या **सिर्फ़ मीरा** राग मारवा गाती है? | Is **Meera the only one** who sings Raag Marwa? |

The first question asks about other ragas. The second asks about other singers. In a separate pair, one speaker says *Meera Raag Marwa gaati hai.* A second asks *‘Meera Raag Marwa gaati hai’ se aapka kya matlab hai?* The reply quotes the statement to ask what the speaker meant. Removing the repeated words loses the object of the question.

## What the Hindi model produced

| Source | Model output, verbatim | Verifier |
|---|---|---|
| Meera Raag Marwa gaati hai. | Meera is going to Marwa. | Withheld |
| मीरा राग मारवा गाती है। | Meera sings a song of sorrow. | Withheld |
| क्या मीरा सिर्फ़ मारवा गाती है? | Is Miraa singing only Marwa? | Withheld |
| क्या मीरा सिर्फ़ राग मारवा गाती है? | Is Miraa singing only "Rag Marwa"? | Chose the intended reading |

The first two inputs both mean “Meera sings Raag Marwa.” The Hindi names a raga and gives no destination or mood. On the third row the model preserved the focus on Marwa, yet the verifier accepted both English alternatives, including the one about other singers. Its lower score across the two directions was 0.997 for the intended reading and 0.945 for the competing reading. Both exceeded 0.70, so it could not choose.

| Prompt type | Romanized, chosen / tried | Devanagari, chosen / tried |
|---|---:|---:|
| Position of *sirf* | 0 / 4 | 1 / 4 |
| Statement or quoted question | 0 / 4 | 1 / 4 |

**2 choices and 14 abstentions.** Both choices matched the intended option. The verifier withheld all four quoted questions. We ran each sentence separately, with and without the word *Raag* in each script. We added the explicit *Raag* variants after inspecting an initial run. Counts cover one final run of 16 related prompts. They measure how often the verifier chose an option. They cannot establish translation accuracy or a general advantage for either script.

## What happens to the repeated phrase?

For the quoted words alone, we simulated four deliveries. The original run used the [lab’s existing replay rule](https://github.com/rbajaj5/hindustani-speech-lab/blob/354302c0b68dd4545b63da17a4434ec4ebd1917c/rigveda/study.py#L128-L139). The Marwa runner recalculates those decisions independently from the identifiers and delays. The four simulations are separate from the 16 translations.

| Second occurrence after A | Repeated-word rule | Queue |
|---|---|---|
| New turn B, proof at 120 ms | Suppress | Play |
| Retry A, proof at 120 ms | Suppress | Suppress |
| Missing proof | Suppress | Defer |
| New turn B, proof at 450 ms | Suppress | Defer |

The queue gets a trusted identifier and waits up to 300 ms. It never reads the sentence. The repeated-word rule always suppresses in this setup. This simulation shows why a quoted phrase needs its own position. Neither rule determines who meant what.

## Reproduce

From the repository root, check the prompt pairs, saved decisions, model hashes and four simulated deliveries offline with Python 3.12 and its standard library.

```sh
python -X utf8 -m unittest -v marwa.test_study
```

For fresh inference, use the [lab’s CUDA environment](../METHODS.md#commands), an idle GPU and the two cached model folders named in `environment.json`. Choose a new output directory for each run.

```sh
python -X utf8 -m marwa.study --models models --out private/marwa-run
```

The runner supplies its own prompts to [inference.py](../inference.py) in memory. Qwen3-4B-Instruct-2507 translates each input. DeBERTa compares the English result against two English options in both directions. [The verifier](../replay.py) chooses an option only when generation finishes and exactly one option scores at least 0.70 in both directions.

In `controls.json`, `text` holds inputs, outputs and four scores per row in option order, translation to option then option to translation. The intended option is `version` (0 or 1). A null `choice` means abstention. The `replay` array contains the four simulated cases. The model weights matched the lab’s recorded hashes.
