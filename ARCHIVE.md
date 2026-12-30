# Earlier speech projects

**Archive.** These are separate experiments, not evidence about the Rig Veda.
The Sanskrit clips below must not be used to identify or evaluate Rigvedic
recitation. [Return to the Rig Veda study](README.md).

## Did the reader say it twice?

[![Hear human Sanskrit readings and compare a simulated retry](videos/ritual-preview.png)](https://github.com/rbajaj5/hindustani-speech-lab/raw/refs/heads/main/videos/ritual-hindi.mp4)

**[Watch the narrated MP4 · 10:51](https://github.com/rbajaj5/hindustani-speech-lab/raw/refs/heads/main/videos/ritual-hindi.mp4)** · [English captions](videos/ritual-hindi.srt) · [Source recordings, timestamps and results](ritual/README.md) · [PyTorch port and transfer experiment](ritual/transfer.py)

**[New: can the waveform clear a false alarm?](ritual/FUSION.md)** · Start at **04:30**. Hear the untouched **प्रतितिष्ठति प्रतितिष्ठति** ending at **04:39**, then see how seven short waveform comparisons check the two passages that Whisper found.

The combined rule located **24/24** pitch-preserving edits and cleared the one false alarm on the replay used to choose its cutoff. At **05:24**, eight different recordings tell a more cautious story: **22/24** edits located and **1/8** originals flagged, exactly the same as embeddings alone. [Matched scores and decisions](ritual/fusion_result.json).

**[Speech embeddings or raw audio?](ritual/EMBEDDINGS.md)** · Start at **02:54**. Hear the unedited **युगे युगे** ending and its pitch-preserving edit back to back at **03:43**. Early Whisper features passed the original and flagged the edit without word positions. The fourth encoder block missed that edit.

At **04:16**, see what happened on eight different recordings. Early features with dynamic time warping located **24/24** pitch-preserving edits versus **17/24** for raw audio, but flagged **1/8** untouched clips versus **0/8**. Fixed timing on the same features already flagged 23/24. These are simulated edits on a small corpus, not evidence of speaker intent.

**[Earlier: dynamic time warping on the GPU](ritual/DTW.md)** · At **01:37** hear a slower copy of विनश्यति. At **01:46** watch the alignment drift by 5.75 ms. At **02:33** hear the false alarm on an unedited reading with युगे युगे.

We fixed the cutoff before testing eight new recordings. DTW flagged **18/24** resampled copies versus **0/24** with a fixed delay. With pitch preservation enabled it flagged **11/24** versus **8/24**. It also flagged **1/8** untouched readings. The queue sends suspect clips for review. It never deletes speech on this evidence alone.

**[Original audio-only GPU experiment](ritual/HUMAN.md)** · Hear a human reading with **तत्र तत्र** at 00:23, a reading with **विनश्यति** once at 00:38, then an edited retry at 00:55. These are other Sanskrit verses from [Su-śrotā](https://huggingface.co/datasets/prathoshap/sushrota-sanskrit-asr-data) (Prathosh A P, IISc, CC BY 4.0). A complete human reading of Kumārila’s verse 49 remains unverified.

Without word positions, the original correlation check passed 8/8 natural repetitions and flagged 11/11 exact copies. It missed 11/11 copies lengthened by 3% and flagged 3/3 deliberate reuses. **Sound alone cannot tell why identical audio was repeated.** The system asks for review, not automatic deletion.

[Original 53 cases](ritual/blind.json) · [Detector](ritual/blind.py) · [Sources and limitations](ritual/HUMAN.md#recordings-and-rights)

### Repetition or retry?

**[Hear विनश्यति विनश्यति at 07:37 and the retry at 07:48](ritual/README.md#repetition-or-retry).** Both histories received the same synthetic sound twice. In [Kumārila’s verse](ritual/README.md#the-lamp-and-its-light) those words belong to positions 4 and 5. In the retry, both deliveries belong to position 4. Only the sender can supply that distinction here.

With reliable, on-time positions the queue played the intended count in all 4,096 schedules per history. With delayed or lost positions it played the right count in **2,939** and withheld **1,157** per history. It decided **230 ms sooner** on average than checking at the deadline, with the same counts. A falsely renumbered retry fooled it every time. These are matched network simulations, not independent speakers or a test of Sanskrit comprehension.

[CUDA replay and CPU check](ritual/repeat.py) · [Results](ritual/repeat.json) · [Qwen's four text responses](ritual/probe.json)

### Hindi translation and playback

A teacher explains a lamp offering. The translator reads **दीपक** as a person's name and turns an instruction into a report. Can a queue solve that? We tested 16 Hindi excerpts from four recorded lectures by two teachers on an RTX 5070 Ti Laptop GPU. The film uses original English commentary. Listen to the Hindi at the linked archives; their recordings are not redistributed here.

The existing verifier withheld everything. A small classifier fitted on the earlier Bengali study admitted three distinct clips. One changed **stomach** to **house**. Here is what happened with that transferred verifier over 24,576 paired synthetic schedules per policy:

| Routine timing | Timer | Queue-aware |
|---|---:|---:|
| Stale playback starts | 1,136 | 201 |
| Final intended option selected and started | 3,776 | 3,951 |
| No start by the deadline | 18,501 | 19,261 |
| Revised only after start | 1,163 | 1,163 |
| Current but wrong option ID | 0 | 0 |

**All 175 additional final matches came from one pair.** Withholding the stomach/house example in a follow-up removed the entire gain (2,813 each), though stale starts still fell from 764 to 117. The queue improved freshness here. This is not evidence of better translation quality.

[GPU comparisons](ritual/results.json) · [Follow-up checks](ritual/veto.json) · [Frozen classifier](ritual/frozen.json) · [Haskell source for the gradient](https://github.com/vladfi1/hs-nn/blob/0b1ee88ed8d02acf723086e12905998ce0f4532c/src/GenericTensor.hs)

## Hyderabad and Lucknow: can a correct translation arrive too late?

[![Watch the narrated Urdu comparison with English captions](videos/urdu-preview.png)](https://github.com/rbajaj5/hindustani-speech-lab/raw/refs/heads/main/videos/urdu-playback.mp4)

**[Watch or download the MP4](https://github.com/rbajaj5/hindustani-speech-lab/raw/refs/heads/main/videos/urdu-playback.mp4)** · [English captions](videos/urdu-playback.srt) · [Listen at the sources and inspect the experiment](urdu/README.md) · [Results by pair](urdu/results.json)

Hear the **original Urdu voices** from two talks in India, with English narration. In Lucknow, “What did you teach us?” came out as “Did you teach me?” A meaning check withheld that clip. A different check asks whether a message that passed is **still the one requested** when playback starts.

We ran speech translation, English choice verification and playback decisions on an RTX 5070 Ti Laptop GPU. Eight excerpts, four per talk, produced 12 within-talk pairs. The editing decisions and delays are simulated. The two policies use identical timing draws, meaning checks and 1.2-second waits.

| Routine simulation · 12,288 schedules per policy | Timer | Queue-aware |
|---|---:|---:|
| Already superseded at playback | 1,586 | 274 |
| Final intended option played | 4,758 | 5,144 |
| No playback by 9.5 seconds | 4,426 | 5,352 |
| Revised only after playback began | 1,518 | 1,518 |
| Current but wrong option | 0 | 0 |

**Of 1,312 prevented stale starts, 386 became final matches and 926 became silence.** All gains in final matches came from one pair per talk. When all replacement payloads were lost, both policies delivered 3,014 final matches. Queue awareness changes timing, not translation accuracy. These are repeated schedules over two talks, not a city or dialect ranking.

## About the lab

**Can a translator deliver the latest message without changing what the speaker meant?** This independent research repository brings the [assured translation experiments](https://github.com/rbajaj5/assured-speech-translation/tree/6cf5f4b04d248b61833b7444ef42becd319f44e5/semantic) to Hindi, Urdu and regional speech. Its first priorities are **Indian Urdu in Hyderabad and Uttar Pradesh**, and **Hindi explanations during Vedic rituals**.

[Listen to Hindi and Urdu](audio/README.md) · [Indian Urdu and Dakhini directory](sources/README.md) · [Ritual Hindi](RITUAL_HINDI.md) · [All 40 text cases](results/README.md) · [Coverage register](sources/coverage.csv)

## Start by listening

| Source | What to listen for | Evidence here |
|---|---|---|
| [Hyderabad, Telangana: Urdu bulletin](https://newsonair.gov.in/share-bulletin/?id=2046572) | A formal Urdu broadcast from India. Compare with [Hyderabad Dakhini](https://boli.unreal-tece.co.in/showcase/boli-dakhini-translation). | 12 Urdu bulletin links and 100 Dakhini record links, not scored |
| [Lucknow, Uttar Pradesh: Urdu bulletin](https://newsonair.gov.in/share-bulletin/?id=2046167) | Compare Urdu and Hindi from the same broadcaster, without assuming the same speaker or story. | 12 Urdu and 12 Hindi bulletin links, not scored |
| [Hindi: hi_in](audio/hi_in_1531.wav) · [Urdu: ur_pk](audio/ur_pk_1531.wav) | Listen for singular versus plural in the island example. The source transcripts already differ. | Four parallel FLEURS items, eight complete recordings, 78.12 seconds total, translated on GPU |
| [Hindi lectures on ritual](ritual/README.md) · [Fieldwork plan](RITUAL_HINDI.md) | Separate recitation, quotation, explanation and instruction. | 16 archival excerpts analyzed separately from the 16 authored prompts. No live field study. |

The **Brahmin practitioner** collection is a priority, with opt-in participation and explicit permission. Do not infer caste from titles, surnames, language or ritual role. An officiant's Hindi explanation and a Sanskrit recitation are different kinds of speech. [Collection plan, Hindi invitation and annotation rules](RITUAL_HINDI.md).

## Earlier pilots

**1. Recorded speech → English text.** [Listen and compare](audio/README.md) includes the Hindi and Urdu originals, source transcripts, parallel English references and actual [SeamlessM4T outputs](results/speech.json). This is an exploratory speech-to-text translation check, not a dialect leaderboard or an end-to-end speech synthesis trial. The FLEURS language configurations are not city labels. The regional broadcast and BoLI links are not part of the model run.

**2. Authored text → English option → simulated queue.** In a draft intended to mean “don't stop here,” Qwen produced **“Stop here now.”** The verifier selected the wrong option. The queue then replaced a stale message with a **newer but wrong** one on 93 schedules. These are repetitions of one constructed failure, not 93 speakers. The Dakhini-inspired prompts need review by speakers in Hyderabad. They cannot support conclusions about a dialect.

| Authored prompts | Intended / wrong / withheld | Schedules | Final intended: timer → queue | Stale: timer → queue | Current wrong: timer → queue |
|---|---:|---:|---:|---:|---:|
| Hindi | 8 / 0 / 0 | 4,096 | 2,087 → 2,840 | 1,005 → 203 | 0 → 0 |
| Urdu | 8 / 0 / 0 | 4,096 | 2,087 → 2,840 | 1,005 → 203 | 0 → 0 |
| Dakhini-inspired draft | 5 / 1 / 2 | 4,096 | 1,302 → 1,774 | 753 → 152 | 270 → 363 |
| Hindi ritual explanations | 14 / 0 / 2 | 8,192 | 4,075 → 5,259 | 1,791 → 329 | 0 → 0 |

**A fresh message can still be wrong.** The queue checks recency, not source fidelity. Even matching the intended option does not certify the translation. For example, “take” versus “bring” can matter even when a water-container choice is correct. In the ritual track the queue avoided 1,462 stale releases: 1,184 became intended selections and 278 became silence. When all replacement payloads were lost, **no track gained final intended selections**. [Full outcomes, including silence and later revisions](results/queue.json).

## Coverage and scope

[249 UN M49 countries and areas](sources/coverage.csv) form the **checklist**, not a claim of exhaustive data. Counts include four clips per FLEURS locale and eight Urdu excerpts from two talks in India. The 16 Hindi lecture excerpts are reported separately because their recording venues were not verified. [Source leads](sources/README.md#further-leads) include South Asia, Fiji, the Caribbean, Mauritius, the Netherlands, South Africa and other diaspora settings. "Not surveyed" never means "not spoken." Country, locality, community name, language, script and speaking context are separate fields.

Hindi and Urdu are not confined to national borders. Do not reduce their differences to script, or label every neighboring language a dialect of standard Hindi. The [Linguistic Survey of India: Uttar Pradesh](https://censusindia.gov.in/nada/index.php/catalog/45240/download/48950/LSI_UTTAR_PRADESH.pdf) and [research on Hindi-Urdu and Dakani](https://doi.org/10.1515/jsall-2025-0006) motivate distinguishing regional histories. The [directory](sources/README.md) also indexes 100 Awadhi and 100 Braj Bhasha records for **separate** comparison.

Next recruitment targets: Delhi and western UP Khari Boli, Lucknow and other UP Urdu speech beyond news, Urdu and Dakhini across Hyderabad and the Deccan, Mumbai contact speech, and city-specific Pakistani Urdu including Karachi and Lahore. Keep neighboring Haryanvi, Kannauji, Bundeli, Bagheli and Bhojpuri, as well as Fiji Hindi and Caribbean Hindustani, separately labeled pending community guidance. Do not manufacture an accent, infer an identity, or turn a country flag into a dialect label.

## Reproduce

Run from the repository root. Audit the supplied artifacts offline with standard Python 3.12, assertions enabled:

```shell
python -X utf8 -m unittest -v test_lab
python -X utf8 replay.py
```

[Methods, model setup, GPU commands, collection sources and rights](METHODS.md) · [Translation environment](results/environment.json) · [Raw text outputs and scores](results/translations.json) · [Recording attribution](audio/README.md#attribution)

This is a research pilot. It does not authorize redistribution of linked archive or ceremonial recordings, nor validate use for live interpretation.
