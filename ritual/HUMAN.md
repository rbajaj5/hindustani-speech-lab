# Can sound alone establish a retry?

[Film](https://github.com/rbajaj5/hindustani-speech-lab/raw/refs/heads/main/videos/ritual-hindi.mp4) · [CUDA measurements](blind.json) · [Detector and stimulus generation](blind.py) · [Clip provenance](recitals/manifest.json)

**No verified human reading of Kumārila’s complete verse 49 was available for this run.** The recording of a person saying both occurrences in that verse is still needed. The [text](README.md#the-lamp-and-its-light), the earlier synthetic playback, human readings of other verses and the edited pairs below are four different things. None of these edits is a reconstruction of the missing reading.

## Listen

- **00:23** · Su-śrotā train 4023. [Bhāgavata Purāṇa 1.10.19](https://vedabase.io/en/library/sb/1/10/19/), including तत्र तत्र, naturally repeated. Peak 0.7416.
- **00:38** · Train 662. [Bhagavad Gītā 4.40](https://vedabase.io/en/library/bg/4/40/), with one विनश्यति. Peak 0.9231.
- **00:55** · The same reading with a **simulated retry**, inserting a copy of the sound at 3.145–3.725 s after a short gap. Peak 1.0000. We let the viewer hear this example although the test rule quarantines it.
- **01:15** · Correlation results. **01:28** · [Dynamic time warping](DTW.md), with a slowed retry (01:37) and an unaltered reading that triggered review (02:33).
- **02:54** · [Speech embeddings](EMBEDDINGS.md). Hear the original and the inserted excerpt at **03:43**.
- **04:30** · [Combining both signals](FUSION.md). Listen to the original 1015 ending at **04:39**.
- **07:25** · Separate test with explicit word positions, using a synthetic voice.

The first two readings are complete corpus clips. Captioned words identify what to listen for, not full translations. The graph follows playback; the decision shown is for the whole clip, not a real-time signal. The subtitles mark each edit.

## Method: original correlation screen

The previous [position queue](repeat.py) cannot make the distinction after its labels are stripped. Here we try a different, **offline, pre-playback** screen: send a clip for review if it contains a very close acoustic copy; otherwise pass it. No words are automatically deleted. The isolated function `scan(signal, device)` receives a mono waveform and compute device only. No packet times, source offsets, transcripts, file names, labels, language model or reference text enter it. Absolute time within the waveform is recoverable; positions are not supplied.

On 16 kHz mono audio, take 160 ms templates every 80 ms. For every template compare all shifts between 200 and 1,500 ms inclusive, one sample at a time. Reject windows with centered RMS below 0.005. The score is the maximum Pearson correlation between two eligible windows. The CUDA implementation computes dot products with FFTs and variances with prefix sums. A score ≥0.995 triggers review. These are engineering choices, not learned thresholds or probabilities. A flag anywhere in the clip counts; these results do not measure localization. Silence or an input too short for comparison has no copy evidence (score zero); **pass does not certify valid speech**.

Eleven recordings: eight containing natural repetition and three with a single spoken विनश्यति. Retain the original, insert a copied speech span after 1,381 samples of silence, then separately test the same insert with gain 0.75 and additive Gaussian noise (nominal 30 dB SNR, seed 281226), or resample it to 103% length, changing both duration and pitch. The manual spans are for constructing tests only; they can include coarticulation or adjacent sounds. No network packets were captured.

| Condition | Clips | Passed | Sent to review |
|---|---:|---:|---:|
| Natural repeated words, other verses | 8 | 8 | 0 |
| Original single विनश्यति | 3 | 3 | 0 |
| Exact copy inserted | 11 | 0 | 11 |
| Gain change plus noise | 11 | 0 | 11 |
| Copy lengthened by 3% | 11 | 11 | 0 |
| Two different human विनश्यति excerpts joined, all ordered pairs | 6 | 6 | 0 |
| Intentional reuse of the very same sample | 3 | 0 | 3 |

These are 53 **conditions on reused clips**, not 53 independent speakers. The last three tests of deliberate reuse are byte-identical to three retry tests by design. Identical audio requires the same decision, even though the intended action differs. The detector found short waveform matches, not intent. Comparing different recordings is easier than comparing two words from one reader. This study cannot establish a speaker-level error rate, a latency benefit, or that a queue improves semantic accuracy.

**Next test:** Obtain consent for a continuous reading of both lines in [the source text](README.md#the-lamp-and-its-light), without edits. Freeze the rule. Scan the unmodified reading before listening to scores, then compare a separate copy-insertion control. Repeat with different readers and codecs. Keep any test annotations away from the detector. For confidence about actual retransmissions, retain trusted event IDs upstream.

## Recordings and rights

**Prathosh A P, [Su-śrotā: Scholar-grade Sanskrit ASR and metre-aware chant practice](https://huggingface.co/datasets/prathoshap/sushrota-sanskrit-asr-data), Indian Institute of Science, Bengaluru, 2026. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).** Public corpus revision 9ea73b50734901a5fabbb98233e062a05d1b71f0. The nine public WAVs are distributed as received. The two original film sources are resampled, level adjusted and encoded, with explicitly edited replays of train 662. [The follow-up](DTW.md) adds train 2072 from the same corpus and its own manifest. No voice cloning. The seven scholar clips, one in-the-wild reading and train 662 are not from the TTS augmentation set. The [manifest](recitals/manifest.json) includes two screened but unused candidates (train 1733 and 3352); listening revealed incomplete target words at the file ends. No assertion of nine distinct readers.

Two further human readings of the single word were inspected locally, from [NIVED47/Sanskrit_ASR_Corpus](https://huggingface.co/datasets/NIVED47/Sanskrit_ASR_Corpus), revision e4c6c1b7332a3ed5e947deb7bf411d7168399d54: test row 5486 and validation row 701. Those WAVs are not redistributed, including in the film. A third candidate (test 6233) was excluded for a clipped ending. For authorized local reproduction, use the dataset viewer WAVs as `private/ritual-film/inspect5486.wav` and `inspect701.wav` respectively. [Expected hashes](blind.py) are checked before analysis.

## Reproduce

Use the existing lab environment in [Methods](../METHODS.md). The CPU verification uses PyTorch, NumPy and SciPy. No model, account or speech API is needed. Use a fresh output path for a new CUDA run.

```shell
python -X utf8 -m ritual.blind
python -X utf8 -m ritual.blind --cuda --out private/public-only.json
python -X utf8 -m ritual.blind --extra private/ritual-film
python -X utf8 -m ritual.blind --cuda --extra private/ritual-film --out private/full.json
```

The first two commands cover the 37 public conditions. The last two include all 53. The recorded run used an RTX 5070 Ti Laptop GPU. All 53 peak scores and actions were independently recomputed on CPU with the same algorithm; each winning window pair was also checked by direct NumPy correlation. Only the public inputs are needed to reconstruct the film. See [render instructions](README.md#reproduce).
