# Rig Veda | When “day by day” belongs twice

[**Listen to RV 1.136.3, opening lines**](https://huggingface.co/datasets/sanganaka/Vedavani-Dataset/blob/e5cb541805abb68e22e7d2345d30c7243c4c003c/AudioFiles/batch_4/Rigvedha_008_0174.wav)
· [All seven recordings](#listening-guide) · [Reproduce](#reproduce) · [Trial ledger](rigveda/results.json)

Listen at **5.7 s** and again at **8.6 s**. The reciters say *divé-dive*
(दिवेदिवे, “day by day”) twice, with *jāgr̥vā́ṁsā* between the two.
Both occurrences belong in the passage. Suppressing the second one as a
network retry would change the text.

**How should a speech player tell a legitimate repeat from a duplicate delivery?**
Start with the recorded phrase. Now imagine the player receives the exact same
audio a second time. A listener may have requested another reading, or the
network may simply have retried. The two histories sound identical.

## Listening guide

We matched seven Vedavani audio excerpts to seven stanzas in Book 1 of
VedaWeb's Rigveda. The links open the dataset's WAV pages, **not complete
hymns**. Times are approximate listening windows from the start of each clip.
Letters identify the matching pāda in the van Nooten and Holland text.

| Stanza and target line | Recording | Listen at (s) |
|---|---|---:|
| 1.1.3b | [Agni, wealth and thriving][r1] | 4.08–6.36 |
| 1.1.7a | [Approaching Agni][r2] | 1.64–3.20 |
| 1.31.7b | [Lasting renown][r3] | 5.00–6.76 |
| 1.34.7a | [The Aśvins][r4] | 2.24–3.43 |
| 1.89.1d | [Protection][r5] | 6.02–7.60 |
| 1.123.4b | [Dawn][r6] | 3.55–4.71 |
| **1.136.3b and c** | [**Two occurrences in one clip**][r7] | **5.70–6.94 and 8.60–10.14** |

These are the eight Book 1 lines with the exact spelling *divé-dive* in
the pinned `vnh` edition. This is not a search for all forms of repetition.
The alignment checks the **whole** Vedavani transcript against Eichler's
Devanagari line after removing spacing and Vedic accent marks. It checks
the matching stanza for the Latin-script form and a Russian rendering
of “day by day” in Elizarenkova's **Rig Veda** translation. These are
textual checks, not automatic phoneme alignment or independent translations.

## What the player did

For each of eight recorded windows, simulate three second deliveries: the next
textual occurrence (wrapping at eight), a requested replay of identical sound,
and an accidental retry of that same sound. The first two should play. The third
should not. The 24 cases per condition are constructed, not independent reciters.

| Policy with on-time, correct identifiers | Correct / 24 | Wanted readings lost | Retries played |
|---|---:|---:|---:|
| Suppress repeated words | 8 | 16 | 0 |
| Suppress near-identical waveforms | 16 | 8 | 0 |
| Check reading request and text position | 24 | 0 | 0 |

**The cost of waiting:** the queue needs a trusted identifier. At 120 ms it
acts; if proof is missing or arrives at 450 ms, it defers all 24 at the
300 ms deadline, including 16 wanted readings. In an adversarial control,
reversing the same/new label on every delivery flips all 24 decisions.
This is not an estimate of real network reliability.

The waveform rule compares signed cosine similarity at a fixed 0.999 cutoff
after linear resampling to 16,000 points and centering. It tests exact copies,
not robustness to changes in pitch, speed or noise. No speech recognizer
inferred the words or positions. CUDA computed waveform similarities on an
RTX 5070 Ti Laptop GPU. Queue logic ran on CPU; independent CPU replay
matched all decisions. **The queue uses additional information**, not a better ear.

## Reproduce

From the repository root, with Python 3.12 and PyTorch:

```sh
python rigveda/study.py --fetch --device cpu
python rigveda/study.py --device cuda
python -m unittest rigveda.test_study
```

The first command retrieves pinned public data into ignored `private/`, then
checks the ledger. The second is optional. Use `--write` only to generate a
new ledger where none exists. [Source code](rigveda/study.py) ·
[WAV hashes, textual IDs, windows and 96 matched scenarios](rigveda/results.json).
No old thresholds, model scores, or non-Rigvedic sound files enter this study.

**Sources.** [VedaWeb, University of Cologne][text] provides the TEI text
and [edition-specific credits and licenses][header], including Detlef Eichler,
van Nooten and Holland, and Tatyana Elizarenkova. Audio and transcripts:
[Sanganaka, IIT Kharagpur, Vedavani][audio] ([paper](https://arxiv.org/abs/2506.00145)).
Only Rigveda records are used. Original recordings and Russian translations
are not bundled. No Gāthā comparison has been made.

## More from the Hindustani Speech Lab

- [Judeo-Urdu in Hebrew script](urdu/judeo_urdu/README.md) · Look up two spellings of *Indar Sabha* across four scripts. This is a text study.
- [Earlier Hindi, Urdu and other Sanskrit experiments](ARCHIVE.md)

[text]: https://github.com/VedaWebProject/vedaweb-data/tree/d3eb8af7324338161520d2d35eae8f7e985a19a5/rigveda/TEI
[header]: https://github.com/VedaWebProject/vedaweb-data/blob/d3eb8af7324338161520d2d35eae8f7e985a19a5/rigveda/TEI/vedaweb_corpus.tei
[audio]: https://huggingface.co/datasets/sanganaka/Vedavani-Dataset
[r1]: https://huggingface.co/datasets/sanganaka/Vedavani-Dataset/blob/e5cb541805abb68e22e7d2345d30c7243c4c003c/AudioFiles/batch_3/Rigvedha_001_0006.wav
[r2]: https://huggingface.co/datasets/sanganaka/Vedavani-Dataset/blob/e5cb541805abb68e22e7d2345d30c7243c4c003c/AudioFiles/batch_3/Rigvedha_001_0014.wav
[r3]: https://huggingface.co/datasets/sanganaka/Vedavani-Dataset/blob/e5cb541805abb68e22e7d2345d30c7243c4c003c/AudioFiles/batch_3/Rigvedha_002_0226.wav
[r4]: https://huggingface.co/datasets/sanganaka/Vedavani-Dataset/blob/e5cb541805abb68e22e7d2345d30c7243c4c003c/AudioFiles/batch_3/Rigvedha_002_0324.wav
[r5]: https://huggingface.co/datasets/sanganaka/Vedavani-Dataset/blob/e5cb541805abb68e22e7d2345d30c7243c4c003c/AudioFiles/batch_4/Rigvedha_005_0111.wav
[r6]: https://huggingface.co/datasets/sanganaka/Vedavani-Dataset/blob/e5cb541805abb68e22e7d2345d30c7243c4c003c/AudioFiles/batch_4/Rigvedha_007_0247.wav
[r7]: https://huggingface.co/datasets/sanganaka/Vedavani-Dataset/blob/e5cb541805abb68e22e7d2345d30c7243c4c003c/AudioFiles/batch_4/Rigvedha_008_0174.wav
