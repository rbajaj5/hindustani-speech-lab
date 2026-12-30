"""Additional Hindi meanings suggested by the physiology literature. Text only."""
import argparse
import hashlib
import json
from pathlib import Path
from unittest.mock import patch

from . import run


def cases():
    yield "clock", "इस अध्ययन में चूहों के मस्तिष्क में SIK3 की भूमिका जाँची गई।", (
        "This study examined the role of SIK3 in the brains of mice.",
        "This study examined the role of SIK3 in the brains of singers."), 0
    yield "clock", "इन चूहों में जागने का समय बदला, कुल नींद नहीं।", (
        "The total amount of sleep changed in these mice, but wake time did not.",
        "Wake time changed in these mice, but total sleep did not."), 1
    yield "clock", "क्या यह लय हर चौबीस घंटे में दोहराती है?", (
        "Does this rhythm repeat every twenty-four hours?",
        "Does this rhythm repeat twenty-four times an hour?"), 0
    yield "clock", "चूहों में यह चक्र लंबा हुआ।", (
        "This cycle became shorter in mice.", "This cycle became longer in humans."), None

    yield "feedback", "गाते समय मीरा को अपनी ही आवाज़ सुनाई दी।", (
        "Meera heard someone else's voice while singing.",
        "Meera heard her own voice while singing."), 1
    yield "feedback", "Aman ne sirf ek recording suni, khud nahin gaaya.", (
        "Aman only listened to a recording and did not sing himself.",
        "Aman sang along with the recording."), 0
    yield "feedback", "हेडफ़ोन में गायिका की अपनी आवाज़ थोड़ी देर से सुनाई दी।", (
        "The singer heard her own voice a little louder through the headphones.",
        "The singer heard her own voice with a short delay through the headphones."), 1
    yield "feedback", "गायक को दूसरे गायक की आवाज़ सुनाई दी।", (
        "The singer heard his own voice.", "The singer heard no voice at all."), None

    yield "altitude", "सभा समुद्र तल से चार हज़ार मीटर ऊपर हुई।", (
        "The gathering took place four thousand metres above sea level.",
        "The gathering took place four hundred metres above sea level."), 0
    yield "altitude", "कमरे में ऑक्सीजन कम थी, लेकिन हवा का दबाव सामान्य था।", (
        "The air pressure was low in the room, but the oxygen level was normal.",
        "The oxygen level was low in the room, but the air pressure was normal."), 1
    yield "altitude", "इस अध्ययन में दोनों ऊँचाइयों पर सुनने की परीक्षा के नतीजों में कोई अंतर नहीं मिला।", (
        "This study found better listening test results at the higher altitude.",
        "This study found no difference in listening test results at the two altitudes."), 1
    yield "altitude", "गायिका ने ऊँचा सुर लगाया।", (
        "The singer went up a mountain.", "The singer sang a lower note."), None


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--models", type=Path, required=True)
    p.add_argument("--out", type=Path, required=True)
    args = p.parse_args()
    def blind_inputs(unseen):
        return [dict(source=s, options=list(opts)) for _, s, opts, _ in cases()]

    with patch.object(run, "inputs", blind_inputs):
        run.run(args.models, True, args.out)
    data = run.read(args.out)
    data["environment"]["cohort"] = "supplemental_research"
    data["environment"]["files"]["marwa/recovery/research_cases.py"] = hashlib.sha256(
        Path(__file__).read_bytes()).hexdigest()
    with args.out.open("w", encoding="utf8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
