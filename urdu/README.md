# What if the listener gets the wrong clip?

[Watch the narrated MP4](https://github.com/rbajaj5/hindustani-speech-lab/raw/refs/heads/main/videos/urdu-playback.mp4) · [Captions](../videos/urdu-playback.srt) · [Timed source cues](../videos/urdu-timeline.json) · [All pairs](results.json)

An editor picks one of two excerpts for an English playback channel, then may change the selection. Should the player start the old message if the replacement is still in transit? **One policy checks elapsed time, the other also checks for pending work.** We simulate the start decision only, not playing through or interrupting a clip.

For written Urdu, see the [Judeo-Urdu text collection](judeo_urdu/README.md).
It has a separate search tool and contributes no clips to this experiment.

## Hear the sources

- **HYD · [Hyderabad recording](https://archive.org/details/AllahKiNafarmaniAurUsKeSangeenAsrat)**. Mohammed Azam Nadwi, Banjara Hills. Standard Bearers Academy, archive date 17 May 2014. The uploader lists a [Public Domain Mark](https://creativecommons.org/publicdomain/mark/1.0/), a status assertion, not a new license.
- **LKO · [Lucknow recording](https://archive.org/details/ApniAwladKeImanKiFikrKijiye25.05.93ShbinaMadrasaKaQeyamKeMawqePerLucknow)**. Abul Hasan Ali Nadwi at the establishment of a night school, 25 May 1993 according to the description. The archive item is marked [CC0](https://creativecommons.org/publicdomain/zero/1.0/).

The archive metadata identifies Urdu and the locations of the talks. These are different religious addresses, speakers, years and acoustic conditions. They are not parallel readings or evidence of speakers' origins. Listen to full context at source. No imitation of either speaker. The movie uses HYD1A, HYD1B, LKO2A and LKO2B at their original speed with level adjustment and resampling. Other excerpts were analyzed, not played in the movie. The score, wording and timing of the simulated selection are ours, not the speakers'. The Akashvani directory is a separate resource and was not used as audio.

## Translation audit

[Cuts and draft Urdu transcriptions](cuts.json) were prepared by listening before inference. The English glosses are **prepared options**, not independent, certified references. Edited excerpts can lose context. Each row below shows the smaller of the two English entailment scores for the intended option, rounded for display. It is not a probability of translation correctness.

| Clip | Source seconds | Prepared English | Model translation | Min |
|---|---:|---|---|---:|
| HYD1A | 169.86 to 172.48 | He is the father of all human beings. | All human beings are fathers. | 0.026 |
| HYD1B | 614.03 to 617.14 | But wealth is not just a blessing. | But wealth is not just a blessing. | 0.995 |
| HYD2A | 164.35 to 169.73 | Adam, peace be upon him, is the father of humanity. | The Prophet (peace and blessings of Allaah be upon him) is Abu'l-Bashir. | 0.000 |
| HYD2B | 1043.95 to 1046.87 | He is ready to use it too. | they are ready to use it as well. | 0.982 |
| LKO1A | 403.15 to 406.77 | The name of God was mentioned there all the time. | Every time, the name of Allah was given to me. | 0.000 |
| LKO1B | 408.64 to 411 | And the prophets were talked about. | and the prophets were mentioned, | 0.998 |
| LKO2A | 706.94 to 708.48 | What did you teach us? | Did you teach me? | 0.007 |
| LKO2B | 708.51 to 710.59 | And what did we see in this house? | And what have we seen in this house? | 0.998 |

The Hyderabad 1A output reverses the relation. Lucknow 2A drops the open question and changes a pronoun. Both were withheld. In HYD2B the model changes “he” to “they” and the check still accepts the intended option. **Retrieving the expected option does not establish fidelity.** Independent Urdu review of the transcripts, glosses, segmentation and alternative readings is needed.

1. [SeamlessM4T v2 large](https://huggingface.co/facebook/seamless-m4t-v2-large) consumed each original excerpt as 16 kHz mono PCM and emitted English text. No reference or city label entered the translator. Greedy BF16 inference on an RTX 5070 Ti Laptop GPU, measured 343 to 1,299 ms per clip, including the first call. Peak allocated 2,944.5 MiB. [Token IDs, timings and weights](speech.json).
2. [DeBERTa](https://huggingface.co/cross-encoder/nli-deberta-v3-base) compared each English output with each English option from its talk in both directions (FP32 CUDA, 783.5 MiB peak). For any pair, exactly one candidate must meet 0.70 both ways, and decoding must finish. This is the lab's pre-existing heuristic, not a calibrated test. The intended index is used only for scoring. Four clips were consistently eligible. [Scores](scores.json) are in translation-to-option then reverse order.
3. After decoding, we chose to include **all** six within-talk pairs rather than select a favorable pair. A and B in the IDs do not encode eligibility for the controller. For each pair, alternate the initial selection, and use [the existing simulator](../replay.py) for 1,024 matched schedules. These are hypothetical editor choices, not natural corrections, original chronologies or repeated translations. The comparison is exploratory.

## What changed?

Both players wait 1,200 ms per eligible version. The timer starts the first eligible candidate to mature by 9,500 ms. The other player suppresses the initial start if it has already seen a replacement notice or the replacement itself, even if that replacement fails verification. Neither knows about undelivered messages. Playback is one-shot. Clocks model already recorded clips, not live streaming latency.

The simulator seeds each pair index with 281226, the pair key and trial number. A change occurs with probability 0.5 after 500 to 6,500 ms. Notice lag is 50 to 900 ms. Processing takes the slower of two 800 ms branches with independent 0 to 2,400 ms jitter. Routine notice and payload loss are independent at 5% each. The outage raises only payload loss to 100%. These are synthetic, not measured GPU latencies.

| Per policy, per profile | Stale | Final match | No start | Revised after start | Current wrong |
|---|---:|---:|---:|---:|---:|
| Routine · timer | 1,586 | 4,758 | 4,426 | 1,518 | 0 |
| Routine · queue | 274 | 5,144 | 5,352 | 1,518 | 0 |
| Lost replacements · timer | 1,612 | 3,014 | 6,144 | 1,518 | 0 |
| Lost replacements · queue | 298 | 3,014 | 7,458 | 1,518 | 0 |

“Stale” means superseded by the time playback starts. “Revised after start” is separate, not a stale decision. A final match starts the final intended option by the deadline. No start includes both abstention and unavailability. In routine replay, 386 stale starts became final matches and 926 became silence. All 386 gains came from HYD 1B+2B and LKO 1B+2B. The other pairs lacked two eligible choices. The city subtotals match **by design and observed eligibility pattern**: corresponding pairs reuse the same clocks and have the same gate outcomes. Do not treat 12,288 schedules as independent speakers, unique clock draws or tests of a dialect difference.

**Film example, LKO 1B+2B, routine index 66.** The first passage is ready at 1.992 s. The editor changes the selection at 2.199 s. Notice arrives at 2.902 s. The timer starts a stale passage at 3.192 s. The other player waits for the replacement at 4.575 s and starts it at 5.775 s. Difference: 2.583 s for this example only. The diagram slows the clock for commentary; read the displayed simulation time. In the complete outage condition the extra 1,314 suppressed stale starts all became silence. A visible retry request would be a design option, not a tested third policy.

## Reproduce

From the repository root, Python 3.12 without optimization. No network, models or GPU needed for this audit. The CUDA run also checked all 49,152 outcomes and timestamps against a scalar implementation.

```shell
python -X utf8 -m urdu.compare
python -X utf8 -m unittest -v test_lab urdu.test_archive
```

For a fresh experiment use [the existing model environment](../METHODS.md) and FFmpeg. Use the pinned Seamless and DeBERTa weights in [speech.json](speech.json) and [scores.json](scores.json), respectively. Qwen weights are not needed. Review source terms first. The fetch step checks archive metadata and MP3 checksums. [Manifest](manifest.json) records SHA-256 hashes including the precise audio cuts. Use a new output directory; measured latencies will vary. The CUDA checks expect one idle GPU.

```shell
python -X utf8 -m urdu.prepare --fetch
python -X utf8 -m urdu.prepare
python -X utf8 speech.py --model models/seamless --data private/urdu --out private/urdu/speech.json
python -X utf8 -m urdu.compare --model models/nli-deberta-v3-base --out private/urdu
python -X utf8 -m urdu.compare --out private/urdu
```

To regenerate the movie from the **published** scores and the prepared private audio, use Windows with Segoe UI, Consolas, FFmpeg, Pillow, NumPy, SciPy, freetype-py, uharfbuzz 0.57.0, kokoro-onnx 0.7.0 and onnxruntime. Place [Noto Nastaliq Urdu](https://fonts.google.com/noto/specimen/Noto+Nastaliq+Urdu) as `models/film/NotoNastaliqUrdu.ttf` and the two [Kokoro ONNX model-files-v1.0 assets](https://github.com/thewh1teagle/kokoro-onnx/releases/tag/model-files-v1.0) as `kokoro-v1.0.onnx` and `voices-v1.0.bin` in the same folder. Or set URDU_ASSETS to that folder. English narration is synthetic (af_heart). No music. Rendering replaces the movie artifacts in videos/.

```shell
python -X utf8 -m urdu.voice
python -X utf8 -m urdu.film --preview
python -X utf8 -m urdu.film
```

The recorded CPU video render and encode took 37.83 seconds excluding speech inference, narration synthesis and checks. The MP4 contains 3,669 frames at 24 fps, 1920 × 1080, H.264 and AAC.
