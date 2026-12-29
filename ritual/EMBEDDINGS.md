# Can the queue keep युगे युगे and catch a slower copy?

[Watch the narrated comparison](https://github.com/rbajaj5/hindustani-speech-lab/raw/refs/heads/main/videos/ritual-hindi.mp4) · [Captions](../videos/ritual-hindi.srt) · [First GPU run results](embeddings.json) · [Fresh readings](embedding_check.json) · [Waveform baseline](DTW.md)

**Yes for this reading, with early speech features.** The waveform test put [the untouched recording](warp_audio/train_2072.wav) on hold. The early layers of Whisper passed it and located all three pitch-preserving copies inserted into separate versions of that recording. A deeper layer passed the original too, but missed all three edits. No detector was given word positions, message IDs, text or a reference performance.

- **02:54** · Compare the raw signal with learned speech patterns.
- **03:06** · Each column is one recording. The amber ID, 2072, contains युगे युगे.
- **03:43** · Hear the original ending, then the same ending with a 6% longer copy of an excerpt. The replay starts at 4.00 s in each clip. The test used both complete recordings. Early-feature costs: **0.2444** on the unaltered clip and **0.0413** on the edit. Lower means a closer match. Only the second triggered review.
- **04:04** · Changing the cutoff after looking at these results is tuning.
- **04:16** · A separate test on eight additional recordings, with no further tuning.
- **04:30** · [Follow-up: confirm the suspected copy with the waveform](FUSION.md). This next experiment uses the eight recordings above for tuning and eight others for evaluation.

This experiment screens for copied audio, not the meaning of a repetition. A flag means **hold the intact clip for review**. The study does not measure an actual message queue's throughput, a human reviewer's decision or the intent of the reader. The [lamp verse](README.md#the-lamp-and-its-light) is not the source of the युगे युगे recording.

## First comparison

The primary representation was the output of encoder block four. The secondary comparisons were the two convolution layers before the attention blocks and the input log-mel spectra. For each representation we set a cutoff at 90% of the lowest DTW cost among nine earlier unmodified recordings, before scoring the eight comparison files. These files were already familiar from the waveform study. We checked the regenerated inputs against its hashes.

| DTW input | Cutoff | Pitch kept: flagged | Pitch kept: located | Pitch changed: flagged / located | Untouched flagged |
|---|---:|---:|---:|---:|---:|
| Waveform, prior protocol | 0.055 | 11/24 | 11/24 | 18 / 18 of 24 | 1/8 |
| Log-mel | 0.03563 | 15/24 | 12/24 | 6 / 0 of 24 | 2/8 |
| Whisper convolutions | 0.11205 | 24/24 | 23/24 | 18 / 13 of 24 | 2/8 |
| Whisper block 4 | 0.47246 | 2/24 | 2/24 | 2 / 2 of 24 | 0/8 |

**Flagged** counts any low-cost match in an edited clip. **Located** also requires at least half of each winning interval inside its corresponding original and inserted span, checked after scoring. This matters: early features flagged the +6% edit of recording 4268, but the winning pair was elsewhere. The two untouched false alarms were 488 and 4268. Four of the eight comparison transcripts contain युगे युगे (668, 2072, 2966 and 5137); none of those four triggered the early-feature rule.

**Did warping itself help?** At the first early-feature cutoff, the fixed-delay comparison already flagged all 24 pitch-preserving edits. The new search and representation therefore matter. The test does not isolate the effect of changing features relative to the older raw-audio implementation. Nor is it a comparison at equal false-positive rates.

After examining the first comparison, we selected the early features and tightened their cutoff to **0.0500**. On those same eight recordings, DTW located 22/24 pitch-preserving edits, flagged 0/8 originals and located just 0/24 resampled edits that also changed pitch. Fixed timing flagged 21/24 pitch-preserving edits. This setting is specific to the pitch-preserving question, not a general replacement for the old screen.

## Fresh test

We fixed the 0.0500 rule before processing eight more recordings selected for consecutive repeated words in the corpus transcripts. No file shared a waveform hash with the first run. The same eight originals received three edits each. These are not 24 independent speakers.

| Method | Edits flagged | Edits located | False alarms |
|---|---:|---:|---:|
| Waveform DTW at 0.055 | 17/24 | 17/24 | 0/8 |
| Early features, fixed delay | 23/24 | Not scored | 1/8 |
| Early features, DTW | 24/24 | 24/24 | 1/8 |

All 24 winning early DTW intervals were entirely inside the source and inserted spans. The **one additional flag** compared with fixed timing was the +6% edit of train 1573: 0.05958 fixed versus 0.04959 warped. Both early-feature methods also flagged [unmodified train 1015](check_audio/train_1015.wav), where the warped match starts near 9.97 and 10.96 s. This is a false alarm by construction, not a claim about which word the reader intended. All four earlier युगे युगे checks still pass with the tighter rule; they are not fresh tests.

The data favor trying early features for pitch-preserving edits. They do not justify deleting a repeated word. Next, freeze a policy and compare substantially more speakers and recording channels, with adjudicated source events, pitch changes, codec variation and a common false-alarm budget.

## Implementation and replay

- [First run](embeddings.py): frozen multilingual [OpenAI Whisper medium](https://github.com/openai/whisper) encoder, no decoder or fine-tuning. Two stride phases offset by 10 ms are interleaved to put both learned representations on the same 10 ms grid as the log-mel comparison. Each vector is centered by the clip mean and L2 normalized. All scores use full utterances; this is offline, not causal inference.
- Frames: 24 per window (240 ms nominal), at least 18 with centered RMS ≥0.005. Search all eligible window starts at nominal lags of 270–1,460 ms. The band allows ±20 ms, including free endpoints. Score cosine distance with a 0.02 penalty per non-diagonal move, normalized by 24. Both constant-offset and warped costs use the same pairs. The GPU computes the encoder states, distance matrices and dynamic programs. A NumPy backtrack verifies each best DTW cost. The three score scales are different; the thresholds are not probabilities.
- [Fresh test](embedding_check.py): same pitch-preserving edit as [before](tempo.py). Take the highest-energy 384 ms on a 20 ms grid, add a 997-sample gap, then reinsert the excerpt at 97%, 103% or 106% of its duration using FFmpeg Rubber Band with pitch factor one. FFmpeg preprocessing is on CPU. The input locations construct the test only. No assumption that this excerpt is a whole word.
- Evidence: [37 public development conditions plus 56 matched conditions](embeddings.json) and [32 additional conditions](embedding_check.json). The waveform comparator uses its saved scores in the first comparison and runs anew for the second. The prior [waveform search](warp.py) used a different grid, template size, shortlist, normalization and cost. No samples from the private listening cut are needed.

With the [speech environment](README.md#reproduce), openai-whisper 20250625, the official multilingual `medium.pt` in `~/.cache/whisper/` and FFmpeg 8.1.1 with Rubber Band, run from the repository root:

```sh
python -X utf8 -m ritual.embeddings --cuda --out new-embeddings.json
python -X utf8 -m ritual.embedding_check --cuda --out new-check.json
python -X utf8 -m ritual.embeddings
python -X utf8 -m ritual.embedding_check
python -X utf8 -m unittest ritual.test_ritual
```

The CUDA commands refuse existing output files or a busy GPU. The two CPU commands check against the committed evidence; the follow-up references the committed first-run hash. Individual PCM hashes may vary with the FFmpeg build. The JSON files include hardware, checkpoint or parent digest, software and data provenance. The film uses the measured scores; the animation is not a recording of live inference.

**Speech credit:** Prathosh A P, Indian Institute of Science, [Su-śrotā](https://huggingface.co/datasets/prathoshap/sushrota-sanskrit-asr-data), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), revision 9ea73b50734901a5fabbb98233e062a05d1b71f0. [Earlier readings](recitals/manifest.json) · [Comparison set](warp_audio/manifest.json) · [Fresh set](check_audio/manifest.json). No TTS augmentation rows were used. Fresh WAVs are distributed unmodified; playback excerpts are cropped, level adjusted, resampled and encoded, with the inserted copy explicitly identified. English narration is synthetic.
