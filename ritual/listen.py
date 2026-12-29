"""Human audio examples used in the public film. Replay the measured stimuli."""
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.signal import resample_poly

from .blind import inputs, trials, read_pcm

AFTER={"blind_source":"human_repeat","blind_single":"human_word","blind_copy":"human_retry",
       "dtw_audio":"human_stretch","dtw_false":"human_false","embedding_pair":"human_compare",
       "fusion_intro":"human_1015"}
EXAMPLES={
    "human_1015":("natural","1015","The sound that triggered review","प्रतितिष्ठति प्रतितिष्ठति",
                  "[Unedited ending] pratitiṣṭhati, pratitiṣṭhati • no inserted audio"),
    "human_repeat":("natural_repeat","4023","Bhāgavata Purāṇa 1.10.19","तत्र तत्र",
                    "[Human reading] tatra tatra • here and there"),
    "human_word":("single_original","662","Bhagavad Gītā 4.40","विनश्यति",
                  "[Human reading] vinaśyati • occurs once"),
    "human_retry":("exact_retry","662","Gītā 4.40 with an inserted copy","विनश्यति विनश्यति",
                   "[Edited replay] vinaśyati • same audio repeated"),
    "human_stretch":("stretch_retry","662","Gītā 4.40 with a slower copy","विनश्यति विनश्यति",
                     "[Edited replay] vinaśyati • second copy 3% longer"),
    "human_false":("natural","2072","An untouched reading flagged for review","युगे युगे",
                   "[Human reading] yuge yuge • no inserted copy"),
    "human_compare":("pitch","2072","One reading, two endings","युगे युगे",
                     "[Reading, then edited replay] yuge yuge • 6% longer copy added in the second ending"),
}
DATA=json.loads(Path(__file__).with_name("blind.json").read_text("utf8"))["test"]


def build():
    rows={(r["kind"],r["source"]):r for r in DATA["rows"]}
    samples={}
    for kind,source,x in trials(inputs()):
        for key,record in EXAMPLES.items():
            if (kind,source)==record[:2]:
                row=rows[kind,source]
                assert row["input_sha256"]==hashlib.sha256(x.astype("<f8").tobytes()).hexdigest()
                mix=resample_poly(x,3,1)
                samples[key]=(row,mix*min(.88/np.abs(mix).max(),.14/np.sqrt(np.mean(mix**2))))
    here=Path(__file__).parent
    follow=json.loads((here/"warp_check.json").read_text("utf8"))
    row=next(r for r in follow["rows"] if (r["kind"],r["source"])==EXAMPLES["human_false"][:2])
    x=read_pcm(here/"warp_audio"/"train_2072.wav")
    assert row["input_sha256"]==hashlib.sha256(x.astype("<f8").tobytes()).hexdigest()
    mix=resample_poly(x,3,1)
    samples["human_false"]=({**row,"seconds":len(x)/16000},
                            mix*min(.88/np.abs(mix).max(),.14/np.sqrt(np.mean(mix**2))))
    from .tempo import stretch
    test=json.loads((here/"tempo.json").read_text("utf8"))
    hit=next(r for r in test["rows"] if r["source"]=="2072" and r["kind"]=="106")
    a=hit["source_start"]
    b=a+6144
    y=np.r_[x[:b],np.zeros(997),stretch(x[a:b],106),x[b:]]
    assert hashlib.sha256(y.astype("<f8").tobytes()).hexdigest()==hit["input_sha256"]
    # Only crop for listening, after checking the full test waveform.
    first,second=x[4*16000:],y[4*16000:]
    mix=resample_poly(np.r_[first,np.zeros(12800),second],3,1)
    samples["human_compare"]=({**hit,"seconds":len(mix)/48000,"first_end":len(first)/16000},
                              mix*min(.88/np.abs(mix).max(),.14/np.sqrt(np.mean(mix**2))))
    replay=json.loads((here/"fusion_replay.json").read_text("utf8"))
    hit=next(r for r in replay["rows"] if (r["source"],r["ratio"])==(1015,100))
    x=read_pcm(here/"check_audio"/"train_1015.wav")
    assert hashlib.sha256(x.astype("<f8").tobytes()).hexdigest()==hit["input_sha256"]
    mix=resample_poly(x[8*16000:],3,1)
    samples["human_1015"]=({**hit,"seconds":len(mix)/48000},
                           mix*min(.88/np.abs(mix).max(),.14/np.sqrt(np.mean(mix**2))))
    assert set(samples)==set(EXAMPLES)
    return samples
