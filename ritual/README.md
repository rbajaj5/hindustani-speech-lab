# Can a queue fix a translation?

[Watch the research film (10 min 51 s)](https://github.com/rbajaj5/hindustani-speech-lab/raw/refs/heads/main/videos/ritual-hindi.mp4) · [English subtitles](../videos/ritual-hindi.srt) · [Timed commentary](../videos/ritual-hindi.json)

**It can stop an outdated choice from starting. It cannot establish that the English is faithful.** When a model turned “fire in the stomach” into fire inside a house, our transferred verifier still selected the reference with the right ID. That discrepancy explains why we report option matches, never “correct translations.”

**00:00–06:09 · [Sanskrit audio without position labels](HUMAN.md).** At 01:28 the [dynamic time warping comparison](DTW.md) begins. Hear the slower edit at 01:37 and the false alarm on a natural repetition at 02:33. The [speech embedding experiment](EMBEDDINGS.md) starts at 02:54. Compare the two endings at 03:43 and see the fresh test at 04:16. The [combined waveform and embedding check](FUSION.md) starts at 04:30. No verified reading of the complete lamp verse was available. The synthetic word-position test and Hindi experiments below are separate.

## Listen at the sources

| Group | Recording | Passage |
|---|---|---|
| Lamp | [Gurudev Amritvani 1166](https://www.awgp.org/en/audio?aid=18&id=1166) | 05:04–06:13. A household lamp offering, including how to prepare the plate and recite the mantra. |
| Offering | [Gurudev Amritvani 1267](https://www.awgp.org/en/audio?aid=18&id=1267) | 09:45–10:14. A reported question about materials and alternatives in a fire offering. |
| Peace | [Kathopanishad, recording 1](https://archive.org/details/Kathopanishad-SwamiAkhandanandSaraswatiJiMaharaj/Kathopanishad_1.mp3) | 19:39–20:12. Hindi explanation of bodily and mental stillness after the introductory peace invocation. |
| Fire | [Kathopanishad, recording 3](https://archive.org/details/Kathopanishad-SwamiAkhandanandSaraswatiJiMaharaj/Kathopanishad_3.mp3) | 33:48 and 38:03–38:43. The teacher moves from ritual fire to analogy. |

The first two are lectures from the collection of **Shriram Sharma Acharya**, the others from **Swami Akhandanand Saraswati**. [AWGP's biography](https://www.awgp.org/hi/literature/book/pranvan_pratibhao_evam_jagruti_aatmao_ko_mahakal_ka_aahvaan/v1.3) and [Anand Sudha's profile](https://www.anandsudha.org/swami-akhandanand.html) describe their family backgrounds. Those are biographical sources, not evidence of how either speaker self-identified for research. No caste or speaker classification. We study speech content, not community differences.

These lectures are **not** field recordings of officiants in live ceremonies. This is a small convenience sample of explanations, reported speech, figurative language and instructions. It does not cover all Vedic traditions. We excluded the Sanskrit recitation itself. The film has synthetic English narration (Kokoro af_heart), human Sanskrit speech from Su-śrotā, a synthetic pronunciation for the position test, no cloned speech and no redistributed Hindi lecture audio. The catalog does not establish permission for public reuse of the recordings. Full recordings and private review files are excluded from Git. [Field collection and consent plan](../RITUAL_HINDI.md).

## The lamp and its light

**06:52 · The verse named in Lamp4.** In the [Hindi recording at 06:08.86](https://www.awgp.org/en/audio?aid=18&id=1166), the teacher mentions the Gāyatrī mantra. Here is [Rigveda 3.62.10](https://vedicheritage.gov.in/hi/samhitas/rigveda/shakala-samhita/rigveda-shakala-samhita-mandal-03-sukta-062/) without Vedic accents:

> तत्सवितुर्वरेण्यं भर्गो देवस्य धीमहि ।<br>
> धियो यो नः प्रचोदयात् ॥१०॥

Our reading: “We meditate on the radiant splendor of the god Savitṛ. May he inspire our thoughts.” The lamp and the count of 24 belong to the teacher's instructions, not the Sanskrit verse.

**07:02 · A different text, not quoted by the teacher in our clips.** Kumārila Bhaṭṭa, *Ślokavārttika*, section on perception (Pratyakṣa), [verse 49 in Devanagari](https://www.transliteral.org/pages/z161111192650/view) and [Roman edition, ŚlōVā.PAS.49ab–cd](https://github.com/aso2101/mimamsa-texts/blob/main/iast/txt/kumarila/slokavarttika/slokavarttika.txt#L941-L942):

> दीपप्रभा यथा तस्मिन् विनश्यति विनश्यति ।<br>
> तथा बहिर्गताप्येषा मूलच्छेदाद्विनश्यति ॥४९॥

*dīpaprabhā yathā tasmin vinaśyati vinaśyati / tathā bahirgatāpy eṣā mūlacchedād vinaśyati*

Our reading: “Just as the light of a lamp disappears when the lamp goes out, so the outward activity of a sense ceases when cut off from its source.” The preceding verses supply the sensory context. The compound **दीपप्रभा** means lamplight (*dīpa* + *prabhā*). It is not the same word as Hindi **दीपक**, the lamp in the recording.

**07:14 · Why keep both occurrences of विनश्यति?** The first is a participle. With तस्मिन् it forms a [locative absolute](https://www.cambridge.org/highereducation/books/the-cambridge-introduction-to-sanskrit/F582EC3F55C22CFDC95FACAE05C0A5D6/absolute-constructions-pronouns-iv/99BCD9C6B3A9E930A91A05A11A1A0268): “when the lamp goes out.” The second is the main verb: the light “disappears.” The final verb in the second line applies the comparison to perception.

## Repetition or retry?

**07:25 · Separate CUDA experiment.** At **07:37** the queue plays *vinaśyati* twice. At **07:48** it plays it once. The [same synthesized word](vinashyati.wav) arrived twice in both histories. The test is about intended playback count, not understanding grammar. It does not change any of the 16 Hindi translations or their scores.

| Source history | Position tags | Required playback | Play all | Merge identical content | Position queue |
|---|---|---:|---:|---:|---:|
| Verse: two intended occurrences | 4, 5 | 2 | 2 | 1 | 2 |
| Retry: one occurrence delivered twice | 4, 4 | 1 | 2 | 1 | 1 |

Here the tags arrive with the sounds. Each row has 4,096 randomized delivery schedules. Checking positions immediately works just as well as a queue in this case. Without tags, the same audio, text and arrival times can arise from either history. No receiver using only those observations can reliably distinguish them.

**08:01 · Model check.** [Qwen3-4B-Instruct-2507](probe.json) ran locally on CUDA, BF16, greedy decoding. We supplied the word twice and an explicit rule about positions, without the rest of the verse. It answered HOLD for unknown positions, TWO for 4/5 and 5/4, but also TWO for 4/4, which should be ONE. Four inputs, one prompt template, no accuracy estimate. The deterministic queue does not use Qwen. Neither system inferred source positions from speech.

**08:12 · Delayed tags.** Each schedule contains exactly two deliveries within a single fixed utterance revision. The sender identifies the source word position **before** transmission. Payloads arrive independently at 20–600 ms. Each position follows its payload by a further 0–950 ms with 5% independent loss. Draws are uniform in integer milliseconds. We reuse the same draws across histories, profiles and policies, seed 281226. The decision deadline is 1,200 ms from the start. In draw 0 the payloads arrive at 181 and 358 ms, the tags at 372 and 865 ms. The queue releases at 865 ms.

| Policy | Right count | Wrong count | Held | Mean added wait |
|---|---:|---:|---:|---:|
| Play all | 4,096 | 4,096 extra | 0 | 0 ms |
| Merge identical content | 4,096 | 4,096 omitted | 0 | 0 ms |
| Check positions immediately | 2 | 0 | 8,190 | 0 ms |
| Check positions at deadline | 5,878 | 0 | 2,314 | 792.97 ms |
| Release as soon as both tags are available | 5,878 | 0 | 2,314 | 562.60 ms |

This table pools **both** histories, 8,192 trials per policy. The film reports each history separately. Added wait is simulated time from the second payload to the decision, including holds; it excludes audio duration and GPU inference. Missing evidence at the check means silence. A policy that waits for the same evidence up to the same deadline gets the same releases by construction. The queue saves 230.37 ms on average here because it can act earlier. The immediate check rarely succeeds because the last payload's tag must have zero lag. These timings are a stress test, not measured network traffic.

**08:34 · Limits.** Remove both tags and the queue holds all 8,192 trials. Assign the retry a new position and it plays an extra word in all 4,096 retry trials. Assign both genuine occurrences the same position and the queue drops a word in all 4,096 verse trials. The rule trusts source identity. In a live stream positions would also need to be scoped by utterance and revision. A speaker repeating a word and an ASR system hallucinating a second source position are not distinguished here.

**Evidence.** [Replay code](repeat.py) · [All five profiles, counts, example decisions and trace hashes](repeat.json) · [Text probe](probe.py) · [Raw prompts, outputs and model hashes](probe.json). The RTX 5070 Ti Laptop ran the batched policy logic and assembled the example audio. Every release mask and decision time matched the independent scalar implementation: 5 policies × 5 profiles × 2 histories × 4,096 schedules = 204,800 decisions. This is a designed logic test, not 204,800 linguistic examples. The content comparator uses one vocabulary ID for the identical payloads. The two deliveries are sorted by arrival, then the queue emits the first instance of each position in source order. Mask 12 plays both arrival slots, 21 reverses them, 1 plays only the first, 0 holds. The film reconstructs its examples from the saved masks and checks the PCM hashes before mixing. [Kokoro hf_alpha](token.py) synthesizes an approximate pronunciation, not a human recitation.

## Inspect the excerpts

The English options are provisional glosses prepared by listening before translation, not independent human ratings. Short excerpts lose context. “Score” is the Bengali-trained rule's value for the intended option, not a calibrated probability of semantic fidelity. See [the cut list](cuts.json) for exact start/stop seconds and source SHA-256 values, [all outputs](scores.json) for competing options, GPU, model weights and timings.

| ID | Start | Role | Prepared option | Direct English output | Score |
|---|---:|---|---|---|---:|
| Lamp1 | 05:04.70 | instruction | For the lamp ritual, take a plate. | Deepak, you have taken a plate in this way | 0.106 |
| Lamp2 | 06:03.06 | explanation | You can find incense sticks anywhere. | You can find sun lights anywhere in it. | 0.136 |
| Lamp3 | 06:06.00 | explanation | Every household has enough ghee for a lamp. | Ghee is cooked and it is also in someone's house. | 0.097 |
| Lamp4 | 06:08.86 | instruction | Light the lamp and incense sticks, then recite the Gayatri mantra twenty-four times. | Deepak burned incense and recited 24 mantras. | 0.107 |
| Offering1 | 09:45.14 | reported question | King Janaka asked whether fewer materials could be used. | So the public asked what we can do. | 0.096 |
| Offering2 | 09:48.81 | reported instruction | He said that without ghee, one can make the fire offering with just the plant-based mixture. | If you don't have ghee, you can use the vegetable ingredients. | 0.563 |
| Offering3 | 10:04.58 | reported instruction | Yajnavalkya said you can use wooden sticks to make the fire offering. | The owner of the house said that you can do it with wood. | 0.111 |
| Offering4 | 10:09.81 | explanation | The point is that the fire ritual can be performed with very few materials. | We can use at least one item for the cost of the trip. | 0.099 |
| Peace1 | 19:39.23 | instruction | Do not keep changing your posture. | So it's going to change the ascent over and over again. | 0.090 |
| Peace2 | 19:45.96 | instruction | Do not talk to your neighbor. | I've been talking to the trusted person. | 0.097 |
| Peace3 | 19:49.25 | instruction | Do not make gestures, right? | It's not a big deal. | 0.100 |
| Peace4 | 20:09.25 | figurative instruction | Do not let your mind wander to your neighbor's house. | I'm going to send my friend to the neighborhood. | 0.095 |
| Fire1 | 33:48.72 | question | How does one attain such a heaven through fire? | How can you get such a cold from fire? | 0.122 |
| Fire2 | 38:02.96 | analogy | There is fire in the stomach and fire outside. | There is fire inside the house and outside. | 0.678 |
| Fire3 | 38:06.34 | explanation | All this worldly activity takes place through fire. | All of this behavior is connected to fire. | 0.645 |
| Fire4 | 38:37.21 | analogy | The fire of knowledge destroys ignorance. | I'm in Jnana Ajni to distract Aditya. | 0.090 |

The word दीपक illustrates a naming ambiguity. Lamp4 preserves the number but changes a request into a report. In Offering2 the output loses the attribution. Peace2 loses the prohibition. Fire2 changes the location. These are readings to review with independent Hindi speakers and a practitioner, not judgments about either teacher. Neither these translations nor the options are ritual advice.

## The transfer test

1. **Source data.** From the [Bengali study at a fixed commit](https://github.com/rbajaj5/assured-speech-translation/tree/6cf5f4b04d248b61833b7444ef42becd319f44e5/semantic), take the direct English output for each of 12 recordings, six from Bangladesh and six from West Bengal. Pair each with its own gloss and the other gloss for the same topic from [the source manifest](https://github.com/rbajaj5/assured-speech-translation/blob/6cf5f4b04d248b61833b7444ef42becd319f44e5/sentences/run/source/results.json). This gives 24 weak labels for clip-to-option matching, not translation correctness labels.
2. **Fit only a classifier.** Score both entailment directions with [DeBERTa](https://huggingface.co/cross-encoder/nli-deberta-v3-base). Fit a three-feature logistic model on minimum and maximum entailment and the Jaccard similarity of lowercased English alphanumeric token sets. Optimize BCE plus 0.01 times squared non-bias weights for 400 full-batch steps from zero, step size 0.5. Leave-one-topic-out: 23/24 binary comparisons, not 23 translations. Then refit on all six topics and [freeze](frozen.json) before Hindi speech inference. No end-to-end speech training.
3. **One actual Haskell port.** [GradMV](transfer.py) translates Vlad Firoiu's [gradMV in GenericTensor.hs](https://github.com/vladfi1/hs-nn/blob/0b1ee88ed8d02acf723086e12905998ce0f4532c/src/GenericTensor.hs) into a PyTorch autograd function. For output gradient g and forward product Mv, the gradients are the outer product of g and v, and M transpose times g. Native PyTorch and the port differed by zero on both gradients on one seeded 7 × 4 CUDA check. The training uses the port. This is not a rewrite of hs-nn or a claim of authorship for the gradient. [MIT notice](HS-NN-LICENSE.txt).
4. **Target data.** [SeamlessM4T v2 large](https://huggingface.co/facebook/seamless-m4t-v2-large) directly translated 16 real Hindi clips (63.51 s) to English, greedy BF16 on an RTX 5070 Ti Laptop GPU; peak 2,963.4 MiB. FP32 DeBERTa and the frozen classifier were also evaluated on CUDA (785.5 MiB peak allocated). The input labels, titles and source names never enter the translation model. Caste and location are not model features.
5. **Choice.** Use all six unordered pairs per recording. Each clip is the query three times with different alternative options. A finished translation is eligible only when exactly one option passes. The fixed verifier requires both entailments ≥0.70. The transferred verifier requires logistic score ≥0.50. The former withheld all 48 decisions. The latter matched 9 and withheld 39: only Offering2, Fire2 and Fire3 were selected, three times each. Fire2's two entailments were 0.0106 and 0.9608, so a high score in one direction can compensate for failure in the other. The rules differ in features and cutoff; no conclusion that source language or transfer alone caused an improvement.

## Matched timing replay

[Code](compare.py) · [Full results and first changed schedules](results.json) · [Shared event logic](../replay.py) · [Veto sensitivity](veto.json)

An editor requests a clip, then possibly replaces it. These are constructed switches, not actual corrections by the teachers. Each player chooses when to start one prepared option. Score the start, not completion. The two players use the same verifier and both wait 1.2 seconds after eligibility. Only the queue-aware player suppresses an old start if a newer notice or replacement has arrived. Neither sees the future or uses intended labels to authorize playback.

Seed 281226, 1,024 schedules per pair, 24 pairs per profile. Alternate initial clip; probability of replacement 0.5 at 500–6,500 ms. Notice delay 50–900 ms. Version readiness is the slower of two 800 ms paths with independent 0–2,400 ms jitter. Routine losses: 5% each for notice and replacement. In the outage, all replacement payloads are lost. Synthetic timing, not observed speech latency. Deadline 9.5 s. Identical clocks across policies and verifiers.

| Profile and verifier | Player | Stale at start | Final ID match | No start | Changed after start | Current wrong ID |
|---|---|---:|---:|---:|---:|---:|
| Either, fixed | Either | 0 | 0 | 24,576 | 0 | 0 |
| Routine, transfer | Timer | 1,136 | 3,776 | 18,501 | 1,163 | 0 |
| Routine, transfer | Queue | 201 | 3,951 | 19,261 | 1,163 | 0 |
| Outage, transfer | Timer | 1,142 | 2,303 | 19,968 | 1,163 | 0 |
| Outage, transfer | Queue | 214 | 2,303 | 20,896 | 1,163 | 0 |

The 935 avoided routine stale starts became **175 final option matches and 760 no-start outcomes**. No start includes verifier abstentions and missing or late replacements. The film follows Fire2+Fire3, routine draw 3: first ready 3.108 s, edit 3.267, notice 3.833, timer starts Fire3 at 4.308, Fire2 ready 5.750, queue starts Fire2 at 6.950. The timer was stale; the queue started the requested option 2.642 s later. The graphic slows the clock to match narration.

**Fragility check, post hoc:** repeat every routine schedule while vetoing one admitted clip at a time. With Fire2 withheld, stale starts fell from 764 to 117 but final matches were 2,813 for both players. Vetoing Fire3 also erased the gain. Vetoing Offering2 left all 175 additional matches intact. Only Fire2+Fire3 had two eligible options. This is evidence about timing under a narrow model, not a performance estimate for Hindi, ritual practice or humans. All 196,608 main CUDA decisions and 147,456 follow-up decisions, including start times, were compared with the scalar implementation.

## Reproduce

Use the [lab environment](../METHODS.md), Python 3.12 with assertions enabled. The saved-score comparisons need only standard Python. The test suite also refits the head on CPU with PyTorch and imports Transformers.

```shell
python -X utf8 -m ritual.compare
python -X utf8 -m ritual.sensitivity
python -X utf8 -m unittest -v test_lab urdu.test_archive ritual.test_ritual
```

For a fresh research run, use a separate checkout. Place lawfully accessible MP3s matching [the manifest](cuts.json) in `private/ritual/` under their listed filenames. No automated archival downloads. Provide a sibling clean checkout of assured-speech-translation at commit 6cf5f4b04d248b61833b7444ef42becd319f44e5. Use the existing lab's pinned Seamless and DeBERTa models; Qwen not required. The verifier fit checks source files against the specified commit. New machine timings may change output hashes.

```shell
python -X utf8 -m ritual.transfer --out private/ritual/frozen.json
python -X utf8 -m ritual.prepare
python -X utf8 speech.py --model models/seamless --data private/ritual --out private/ritual/speech.json
python -X utf8 -m ritual.compare --model models/nli-deberta-v3-base --out private/ritual --frozen private/ritual/frozen.json
python -X utf8 -m ritual.compare --out private/ritual --frozen private/ritual/frozen.json
```

To verify the repetition experiment, run the CPU check below. The two GPU commands are optional fresh runs on an idle GPU, with the pinned Qwen weights from [Methods](../METHODS.md) and an existing private output directory. They refuse to overwrite results.

```shell
python -X utf8 -m ritual.repeat
python -X utf8 -m ritual.repeat --cuda --out private/repeat.json
python -X utf8 -m ritual.probe --model models/Qwen3-4B-Instruct-2507 --out private/probe.json
```

The post hoc script uses the published results and writes ritual/veto.json with `python -X utf8 -m ritual.sensitivity --cuda`. The film uses the published scores. Follow the [Urdu film setup](../urdu/README.md#reproduce) with Nirmala.ttc for Hindi. The public render uses the included synthetic WAV and [Su-śrotā recordings](HUMAN.md#recordings-and-rights), no private recordings. To synthesize a separate copy run `python -X utf8 -m ritual.token private/token.wav` with the same Kokoro assets. For the pitch-preserving edit use FFmpeg 8.1.1 with Rubber Band as in [the embedding study](EMBEDDINGS.md). Render with `python -X utf8 -m ritual.voice`, then `python -X utf8 -m ritual.film`. The H.264/AAC film is 1920 × 1080 at 24 fps (15,633 frames), rendered and encoded on CPU in 173.83 s excluding synthesis, setup and GPU inference. The optional local-only `--listen` cut requires the four prepared WAV excerpts and is not for publication.
