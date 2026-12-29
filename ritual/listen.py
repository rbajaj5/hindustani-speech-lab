"""Human audio examples used in the public film. Replay the measured stimuli."""
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.signal import resample_poly

from .blind import inputs, trials

AFTER={"blind_source":"human_repeat","blind_single":"human_word","blind_copy":"human_retry"}
EXAMPLES={
    "human_repeat":("natural_repeat","4023","Bhāgavata Purāṇa 1.10.19","तत्र तत्र",
                    "[Human reading] tatra tatra • here and there"),
    "human_word":("single_original","662","Bhagavad Gītā 4.40","विनश्यति",
                  "[Human reading] vinaśyati • occurs once"),
    "human_retry":("exact_retry","662","Gītā 4.40 with an inserted copy","विनश्यति विनश्यति",
                   "[Edited replay] vinaśyati • same audio repeated"),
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
    assert set(samples)==set(EXAMPLES)
    return samples
