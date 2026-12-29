# Hindustani Speech Lab · हिन्दुस्तानी · ہندوستانی

**Can a translator deliver the latest message without changing what the speaker meant?** This independent research repository brings the [assured translation experiments](https://github.com/rbajaj5/assured-speech-translation/tree/6cf5f4b04d248b61833b7444ef42becd319f44e5/semantic) to Hindi, Urdu and regional speech. Its first priorities are **Indian Urdu in Hyderabad and Uttar Pradesh**, and **Hindi explanations during Vedic rituals**.

[Listen to Hindi and Urdu](audio/README.md) · [Indian Urdu and Dakhini directory](sources/README.md) · [Ritual Hindi](RITUAL_HINDI.md) · [All 40 text cases](results/README.md) · [Coverage register](sources/coverage.csv)

## Start by listening

| Source | What to listen for | Evidence here |
|---|---|---|
| [Hyderabad, Telangana: Urdu bulletin](https://newsonair.gov.in/share-bulletin/?id=2046572) | A formal Urdu broadcast from India. Compare with [Hyderabad Dakhini](https://boli.unreal-tece.co.in/showcase/boli-dakhini-translation). | 12 Urdu bulletin links and 100 Dakhini record links, not scored |
| [Lucknow, Uttar Pradesh: Urdu bulletin](https://newsonair.gov.in/share-bulletin/?id=2046167) | Compare Urdu and Hindi from the same broadcaster, without assuming the same speaker or story. | 12 Urdu and 12 Hindi bulletin links, not scored |
| [Hindi: hi_in](audio/hi_in_1531.wav) · [Urdu: ur_pk](audio/ur_pk_1531.wav) | Listen for singular versus plural in the island example. The source transcripts already differ. | Four parallel FLEURS items, eight complete recordings, 78.12 seconds total, translated on GPU |
| [Hindi explanation of Agnihotra](https://www.youtube.com/watch?v=6ld0uZZdGQ0) · [Teaching examples](RITUAL_HINDI.md) | Separate recitation, quotation, explanation, question and instruction. | Public leads and 16 authored Hindi test prompts; **no verified practitioner recordings included yet** |

The **Brahmin practitioner** collection is a priority, with opt-in participation and explicit permission. Do not infer caste from titles, surnames, language or ritual role. An officiant's Hindi explanation and a Sanskrit recitation are different kinds of speech. [Collection plan, Hindi invitation and annotation rules](RITUAL_HINDI.md).

## Two separate pilots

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

[249 UN M49 countries and areas](sources/coverage.csv) form the **checklist**, not a claim of exhaustive data. Two FLEURS locales have audio in this pilot. [Source leads](sources/README.md#further-leads) include South Asia, Fiji, the Caribbean, Mauritius, the Netherlands, South Africa and other diaspora settings. "Not surveyed" never means "not spoken." Country, locality, community name, language, script and speaking context are separate fields.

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
