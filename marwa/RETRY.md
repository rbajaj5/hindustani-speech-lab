# Which of the 14 abstentions can we recover?

**Ten of the fourteen.** On the [original prompts](README.md), both previously correct choices survived. Rechecking the original English recovered one more. A second translation with the focus marked recovered nine. Four cases still needed review. None of the 12 released options was wrong.

[All 56 decisions](decisions.csv) · [First GPU run](gpu.json) · [Later challenge](challenge.json) · [Offline verification](audit.py)

## What counts as an error?

The system can release one of two prepared English sentences or abstain. A false positive is any release of the wrong option, including **any** release when neither option fits. The raw English generation is intermediate evidence. Only the selected prepared sentence is released. A correct selection alone cannot establish that a free translation is faithful.

| Group | Prompts | Original correct | Revised correct | Revised wrong | Revised abstained |
|---|---:|---:|---:|---:|---:|
| Marwa development examples | 16 | 2 | 12 | 0 | 4 |
| New performers, ragas and instruments | 16 | 5 | 7 | 0 | 9 |
| Neither option valid | 8 | 0 | 0 | 0 | 8 |
| Later alternatives with the same grammar | 12 | 3 | 8 | 0 | 4 |
| Later alternatives, neither valid | 4 | 0 | 0 | 0 | 4 |

The original verifier also made zero wrong selections on these sets. Among the first 16 transfer cases the new policy gained four and lost two previously correct selections. One loss was a useful warning. For *क्या सिर्फ़ अमन सितार बजाता है?*, the initial translation changed Aman to Amarnath and moved “only” to the instrument. The original verifier still picked the intended option. The revised check withheld it.

**How much work does the model do?** Grammar alone distinguishes the options on all 16 original examples. With a small name dictionary, the source rules alone selected all 44 intended options and rejected all 12 invalid pairs. That shortcut works because the choices were written to fit these templates. The GPU policy additionally demands supporting model output and released 27 of 44. The results show a change in selective verification on this small vocabulary. They do not establish a benefit over hand-written rules for this fixed task or guarantee zero errors on new language.

## Why one more pass helps

For *Kya sirf Meera Marwa gaati hai?*, the original model wrote “Does Meera Marwa only go?” The retry sees *Kya sirf [Meera] Marwa gaati hai?* and produces “Is Meera the only one who sings Marwa?” Both English alternatives still score above 0.70 in each direction. The Hindi restricts the **singer**, and only one alternative also matches the generated English.

1. Check the first translation. If it qualifies, keep the option. Otherwise try the [marked prompt](retry.py) once. The brackets surround the word following *sirf*, including a second word for *Raag* plus a name. Seven unrelated examples demonstrate the constructions.
2. Require completed generation and the same verb, question type and scope as the Hindi. Compare the English with the two options after normalizing case, quotation marks, whitespace, Mira/Miraa/Meera and Rag/Raag. Two narrow progressive forms are treated as equivalent for this focus test. Exactly one option must match.
3. Keep the lab’s 0.70 floor in **both directions** for that option. The original rule required only one option above the floor. The new rule permits two above it when the wording and the source checks distinguish them. [Check the performer and musical object](anchors.py) in their respective positions, using an explicit Devanagari glossary. If either pass fails these checks, it cannot release that option.

**Four original cases remain unresolved.** Both Devanagari singer-focus questions came back with “only” on the music. The Romanized statement with *Raag* put the verb last, and its quoted question lost “Marwa”. Guessing the target from the prompt template would hide those failures.

## Controls and failures

We inspected the original 16 when developing the prompts. The [earlier attempts](pilots.py) and their raw scores are retained. Rates from this development set are optimistic.

| Original 16, using each method separately | Correct | Wrong | Abstained |
|---|---:|---:|---:|
| Original prompt and verifier | 2 | 0 | 14 |
| Glossary prompt and original verifier | 2 | 2 | 12 |
| Examples and original verifier | 5 | 0 | 11 |
| Contrast examples and original verifier | 7 | 1 | 8 |
| Marked retry alone and original verifier | 7 | 0 | 9 |
| Retry with normalized English match and score floor alone | 12 | 2 | 2 |
| Revised checks on the original translations alone | 3 | 0 | 13 |
| Revised checks with one retry | 12 | 0 | 4 |

The [first additional cases](checks.py) exposed a weakness in a separate offline test. We substituted each wrong candidate for the model output and gave it perfect scores and the competing option zero. On the first 40 inputs, **4 of 48** such substitutions passed the grammar check. Each substituted a singer or a raga. We added the name check, then ran [16 further inputs](challenge.py) on the GPU with alternatives of the same grammatical form. Together the two sets produced **24 of 68** wrong releases without the name check and **0 of 68** with it. These are constructed stress tests, separate from the observed GPU decisions.

Reversing both options and their saved score pairs offline preserved the mapped decisions for all 56 rows. Each question still counts once. The small groups share templates and vocabulary. Unknown spellings, more complex syntax and new uses of *sirf* need separate testing.

## Reproduce

From the repository root with Python 3.12, replay the scores and verify the saved evidence offline.

```sh
python -X utf8 -m marwa.audit --rows
python -X utf8 -m unittest -v marwa.test_study marwa.test_retry
```

In [decisions.csv](decisions.csv), a blank target means neither option fits. Blank baseline and final choices mean abstention. The numbers 0 and 1 refer to the corresponding option columns. In the GPU records each score pair is ordered translation to option, then option to translation. The audit checks all 16 baseline translations, completion flags and score vectors against [controls.json](controls.json) exactly.

For the [CUDA environment](../METHODS.md#commands) with local model weights and new output directories, run the two batches separately.

```sh
python -X utf8 -m marwa.run_retry --models models --out private/marwa-retry
python -X utf8 -m marwa.challenge --models models --out private/marwa-challenge
python -X utf8 -m marwa.audit private/marwa-retry/gpu.json --challenge private/marwa-challenge/challenge.json --json
```

The two recorded batches ran 128 and 32 translations on an RTX 5070 Ti Laptop GPU with Qwen3-4B-Instruct-2507 and DeBERTa. The [runner](run_retry.py) shuffles single inputs. Qwen sees the prompt and the source. DeBERTa sees each generated translation and each English option. Neither receives the answer index. All variants were generated up front for comparison, including retries that a live policy could skip. The rule checks and scoring run on CPU. Timings and general translation accuracy were outside this test.
