# Can the waveform clear the last false alarm?

[Watch the narrated experiment](https://github.com/rbajaj5/hindustani-speech-lab/raw/refs/heads/main/videos/ritual-hindi.mp4) · [Captions](../videos/ritual-hindi.srt) · [Scores and decisions](fusion_result.json) · [Earlier comparison](EMBEDDINGS.md)

**Yes on the replay. No improvement on the next eight recordings.** The combined screen kept the previous 24 edited clips in review and let all eight untouched recordings play. We designed the check after inspecting that set. On a separate set the combined screen made exactly the same decisions as embeddings alone: 22 of 24 inserted copies located, one false alarm in eight unchanged readings.

## Listen and inspect

- **04:30** · Why did the original detector object? At **04:39**, hear the unaltered ending of [train 1015](check_audio/train_1015.wav), including प्रतितिष्ठति प्रतितिष्ठति. We play the excerpt from 8 s; the full recording was scored. The transcript identifies what to listen for, not the exact intervals the model found.
- **04:46** · Whisper proposes a pair of passages. The waveform check compares those passages, rather than a different pair elsewhere in the clip.
- **04:59** · The original had only three of seven strong correlations (median 0.546). Even the weakest edited case on the replay, train 79 at 103% length, had five (median 0.767). We picked 0.70 after examining the replay.
- **05:11** · Compare methods on the replay. **05:24** · See the unchanged rule on recordings from eight other rows of the same corpus.

## What went to review?

| Rule | Replay edits | Replay false alarms | New edits | New false alarms |
|---|---:|---:|---:|---:|
| Waveform DTW anywhere | 17/24 | 0/8 | 15/24 | 1/8 |
| Early Whisper features + DTW | 24/24 | 1/8 | 22/24 | 1/8 |
| Require both original clip flags | 17/24 | 0/8 | 13/24 | 0/8 |
| Whisper plus local 192 ms waveform DTW | 16/24 | 0/8 | 7/24 | 1/8 |
| **Whisper plus seven local correlations** | **24/24** | **0/8** | **22/24** | **1/8** |

Each cell counts clips flagged, not individual words, successful translations or real packet retries. A flag means hold the intact clip for review, never automatically erase a word. The combined rule's embedding match also located the inserted audio in all 24 replay flags and all 22 new edit flags: at least half of each matched interval fell in the corresponding source and copy span. By comparison, the raw detector's best match located the edit in only 12 of its 15 new flags. Locations were checked after detection.

**What broke on the new recordings?** Both 106% copies of train 2086 and 3198 exceeded the embedding cost limit (0.0572 and 0.0760). Their median waveform similarities were above 0.97, but the second stage can only veto an existing flag. It cannot add a missed one. The untouched [train 2065](fusion_audio/train_2065.wav) had cost 0.0453 and median 0.8803, so both stages agreed on the same wrong decision. Its selected passages start around 6.94 and 7.19 s. The original [युगे युगे recording](warp_audio/train_2072.wav) still passes, as do the other seven earlier originals in the regression check.

## Method

Each set contains eight human recordings and three simulated pitch-preserving edits per recording: a 384 ms high-energy excerpt reinserted at 97%, 103% and 106% length, after a gap of 997 samples. We used the [same stimulus generation](embedding_check.py) and verified the 32 previous input hashes and scores. The new set was selected by repeated words in transcripts before scoring. There is no claim of independent speakers. These edits do not establish how a live transport would distort its audio.

1. [Find the candidate](embeddings.py) with the existing convolutional features from multilingual Whisper medium and dynamic time warping. Cost at most 0.05 makes the candidate eligible. No word positions, transcript or delivery labels enter scoring.
2. [Check the same passages](fragment.py). At 16 kHz, take seven overlapping 60 ms pieces starting every 30 ms within the 240 ms reference. For each piece, search sample offsets within ±20 ms of the corresponding position at the proposed second start. Use peak normalized, mean-centered waveform correlation. Ineligible offsets, including centered RMS below 0.005, receive −1. The seven overlapping values are not independent votes.
3. [Decide](fusion_rule.py): require both an eligible embedding cost **and** median correlation ≥0.70. This is equivalent to at least four of the seven correlations reaching 0.70. We computed both scores on every clip for analysis. This is an offline experiment, not an online latency claim.

The original raw DTW threshold was 0.055. For comparison [local DTW](fusion.py) searched 192 ms windows at shifts of 0, 12, 24, 36 and 48 ms within the embedding match, adjusting the nominal lag by −10, 0 or +10 ms before the original banded alignment. Neither this variant nor the unmodified two-flag intersection solved the replay. No thresholds were readjusted after the separate test. The additional screen did not demonstrate a general advantage.

## Reproduce

[Matched replay](fusion_replay.json) · [Separate test](fusion_fresh.json) · [Original code and hashes](embedding_check.json) · [New source manifest](fusion_audio/manifest.json)

Use the [embedding environment](EMBEDDINGS.md#implementation-and-replay) and run from the repository root. Default CPU mode verifies the saved evidence. The local comparison checks winning lags using NumPy correlations and independently recomputes the decisions.

```sh
python -X utf8 -m ritual.fusion_rule
python -X utf8 -m ritual.fusion
python -X utf8 -m ritual.fusion --fresh
python -X utf8 -m unittest ritual.test_ritual
```

For a fresh CUDA replay with separate outputs, use:

```sh
python -X utf8 -m ritual.fusion --cuda --out replay-run.json
python -X utf8 -m ritual.fusion --fresh --cuda --out new-run.json
python -X utf8 -m ritual.fusion_rule --cuda --out correlation-run.json
```

The last command measures local correlations on the committed candidate locations, not the alternate output paths. All three CUDA runs used the RTX 5070 Ti Laptop GPU. Neural inference, alignment searches and local correlations ran on GPU. Audio preparation, backtracking, review decisions and video encoding ran on CPU. Hardware guards require a single quiet GPU. The full JSON includes per-condition input hashes and scores. Different FFmpeg builds can change edit hashes.

**Credit:** Prathosh A P, Indian Institute of Science, [Su-śrotā](https://huggingface.co/datasets/prathoshap/sushrota-sanskrit-asr-data), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), revision 9ea73b50734901a5fabbb98233e062a05d1b71f0. The additional WAVs are distributed unchanged. The film excerpt of 1015 was trimmed, level adjusted, resampled and encoded. No speech was inserted into that excerpt.
