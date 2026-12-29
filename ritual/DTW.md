# Can the queue catch a slower copy without losing a repeated word?

[Watch the narrated film](https://github.com/rbajaj5/hindustani-speech-lab/raw/refs/heads/main/videos/ritual-hindi.mp4) · [Captions](../videos/ritual-hindi.srt) · [Original correlation experiment](HUMAN.md) · [Source-position experiment](README.md#repetition-or-retry)

**Use dynamic time warping (DTW) to request review, not to delete words.** With the cutoff fixed, DTW flagged 18/24 resampled copies on eight new recordings, but also flagged one unmodified reading. On the same excerpts with pitch preservation enabled it flagged 11/24. The score measures acoustic similarity, not intent or semantic correctness. An intentional paste and a retry can be identical.

## Listen for the difference

- **00:38, 00:55 and 01:37:** A person says विनश्यति once in Bhagavad Gītā 4.40. Compare the edited exact retry with the copy made 3% longer. No verified human reading of the full [lamp verse](README.md#the-lamp-and-its-light) was available. The adjacent occurrences of विनश्यति here are **edits**, not a recitation of that verse.
- **01:46:** The best alignment accumulates 23 samples (5.75 ms at 4 kHz) of extra delay over 192 ms. The plot shows the saved path, not a fitted line. A fixed delay gives a best cost of 0.2853; allowing time to warp gives 0.0107. The lower cost triggers review.
- **01:59 and 02:12:** See how the cutoff was chosen and then tested on new clips. At **02:33** hear [train 2072](warp_audio/train_2072.wav), the false alarm. No insert was made. The best match starts near 6.14 and 7.01 seconds in the reading containing युगे युगे. This is a clip-level label, not a forced alignment of Sanskrit syllables.
- **02:41:** Repeat the comparison while asking the time-stretcher to preserve pitch. **02:54** begins the [speech embedding comparison](EMBEDDINGS.md). **04:30** begins [local waveform confirmation](FUSION.md). **07:25** starts a separate demonstration with explicit position tags. The audio-only detector never sees those tags.

## Counts sent to review

All numbers count clips flagged anywhere, not words removed or successful translations. The rigid and DTW arms search the same pairs, using the same cost scale. Rigid is **not** the original 16 kHz correlation detector. The fixed threshold comparison is not at matched false-positive rates: warping can only lower the cost.

| Development stimulus | Original correlation | Rigid ≤0.055 | DTW ≤0.080 | DTW ≤0.055 |
|---|---:|---:|---:|---:|
| Natural repeated speech | 0/8 | 0/8 | 3/8 | 0/8 |
| Single विनश्यति | 0/3 | 0/3 | 1/3 | 0/3 |
| Two distinct recordings joined | 0/6 | 0/6 | 2/6 | 0/6 |
| Exact retry | 11/11 | 11/11 | 11/11 | 11/11 |
| Gain change and noise | 11/11 | 11/11 | 11/11 | 11/11 |
| Resampled to 103% length | 0/11 | 0/11 | 11/11 | 11/11 |
| Intentional identical paste | 3/3 | 3/3 | 3/3 | 3/3 |

[53 matched conditions](warp.json) reuse 11 recordings. The initial DTW cutoff was 0.080. **We selected 0.055 after inspecting these scores**, not prospectively. On the 11 stretched edits at least 94.8% of the winning path cells per clip fell in both the original and inserted spans. The three deliberate pastes reuse exactly the same input bytes as three retry trials.

| New recordings, 0.055 fixed | Rigid | DTW |
|---|---:|---:|
| Unaltered readings with repetition | 0/8 | 1/8 |
| Resample to 97% / 103% / 106% | 0 / 0 / 0 of 8 each | 6 / 6 / 6 of 8 each |
| All resampled edits | 0/24 | 18/24 |
| Preserve pitch, 97% / 103% / 106% | 2 / 4 / 2 of 8 each | 4 / 4 / 3 of 8 each |
| All pitch-preserving edits | 8/24 | 11/24 |

[Follow-up](warp_check.json) · [Pitch sensitivity and post-score overlap](tempo.json). The eight additional corpus clips were selected from transcripts with repetitions, not sampled at random or guaranteed speaker-disjoint. The same eight originals serve both comparisons. Each contributed its highest-energy 384 ms on a 20 ms grid, not necessarily a whole word or a repeated word. We inserted a transformed copy after a 997-sample gap. Resampling changes pitch too. The additional sensitivity uses FFmpeg Rubber Band, pitch factor 1, tempo 100 divided by the requested length percentage, half-second padding trimmed after processing. This changes the algorithm as well as the pitch setting; it does not isolate a causal effect of pitch.

After scoring, we measured what fraction of each winning time interval lay inside the corresponding source or inserted span and took the smaller fraction. For the 18 flagged resampled edits the minimum was 84.9%; for the 11 flagged pitch-preserving edits it was 67.9%. This is a localization check, not a change to the decision rule. Repeated edits of one clip are correlated. There were no recorded network failures, no test of live latency and no independent speaker-level accuracy estimate.

## How the detector works

1. [Scan only the waveform](warp.py). Resample 16 kHz mono to 4 kHz. Compute log magnitudes on 16 ms Hann windows every 8 ms; subtract each frequency's clip mean. Flatten 23 spectra per 192 ms template. For each anchor, retain the most cosine-similar eligible later window at a 224–1,480 ms lag. Require centered RMS ≥0.005 in both windows and room for the search band. Keep at most 96 pairs. This is offline: it uses the whole clip.
2. Normalize both signals by the mean and standard deviation of their respective nominal templates. Compare squared sample differences within ±16 ms. Rigid uses a constant offset. DTW minimizes the accumulated cost over monotone alignments, allowing diagonal, horizontal and vertical moves. Each non-diagonal step costs another 0.02. Start and finish are free within the candidate band. Divide by 768 reference samples and take the minimum across pairs. Silence or insufficient audio yields no comparison, not proof of valid speech.
3. A low cost requests review of the intact clip. A missing receipt is not evidence that a word should be removed. Preserve the original and consult source identity or a human when needed. The bounded search can miss later retries or clips whose best pair never makes the shortlist.

## Reproduce

PyTorch CUDA ran the spectral search and dynamic program on an NVIDIA GeForce RTX 5070 Ti Laptop GPU. SciPy or FFmpeg prepares the audio on CPU. A separate NumPy backtrack checks the best DTW cost per input. CPU replays checked the saved scores within 0.000001. The film render is CPU work. See each JSON for versions, memory and input digests. For pitch reproduction use FFmpeg 8.1.1 with the Rubber Band filter; different builds may produce different PCM.

From the repository root, using the [speech environment](README.md#reproduce):

```sh
python -X utf8 -m ritual.warp
python -X utf8 -m ritual.warp_check
python -X utf8 -m ritual.tempo
python -X utf8 -m unittest ritual.test_ritual
```

The first command checks the 37 public development conditions. To check all 53, add `--extra private/ritual-film` with the [two separately acquired WAVs](HUMAN.md#recordings-and-rights). The other commands use only public inputs. For new GPU measurements use unused output paths; original evidence is not overwritten:

```sh
python -X utf8 -m ritual.warp --cuda --out new-warp.json
python -X utf8 -m ritual.warp_check --cuda --out new-check.json
python -X utf8 -m ritual.tempo --cuda --out new-tempo.json
```

The follow-up scripts reference the committed development and follow-up artifacts, respectively. The hardware guard requires one visible, quiet GPU. No model training or remote inference.

**Audio credit:** Prathosh A P, Indian Institute of Science, [Su-śrotā](https://huggingface.co/datasets/prathoshap/sushrota-sanskrit-asr-data), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). [Eight additional WAVs and original row IDs](warp_audio/manifest.json), revision 9ea73b50734901a5fabbb98233e062a05d1b71f0, unmodified in the repository. No TTS augmentation rows. The film adjusts levels, resamples and encodes the clips; inserted copies are identified on screen. [Development recordings and usage](HUMAN.md#recordings-and-rights).
