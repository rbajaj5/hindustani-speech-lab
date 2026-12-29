"""Post hoc: hold each accepted source in turn without changing clocks or denominators."""
import argparse
import json
from collections import Counter

from replay import OUTCOMES, TRIALS, tape, replay
from .compare import HERE, read, sha


def sensitivity(device="cpu"):
    data=read(HERE/"results.json")
    pairs=data["transfer"]["pairs"]
    allowed=sorted({k for name,p in pairs.items()
                    for k,(ok,*_) in zip(name.split("+"),p["versions"],strict=True) if ok})
    report={}
    for omit in allowed:
        rows=[]
        for name,p in pairs.items():
            versions=[(ok and clip!=omit,score,a,b)
                      for clip,(ok,score,a,b) in zip(name.split("+"),p["versions"],strict=True)]
            rows.extend(tape("ritual:"+name,versions,i,"routine") for i in range(TRIALS))
        result=replay(rows,device)
        report[omit]={k:dict(Counter(OUTCOMES[c] for c,_ in outputs))
                      for k,outputs in result.items()}
    return dict(analysis="post hoc one-clip veto, matched routine schedules",backend="cuda",
                source=sha(HERE/"results.json"),veto=report)


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("--cuda",action="store_true")
    path=HERE/"veto.json"
    if ap.parse_args().cuda:
        from speech import save
        import subprocess
        status=subprocess.check_output(["nvidia-smi","--query-gpu=memory.used,utilization.gpu",
                                        "--format=csv,noheader,nounits"],text=True)
        used,util=map(int,status.split(","))
        if used>1200 or util>15:
            raise RuntimeError("GPU busy; defer")
        save(path,sensitivity("cuda"))
    else:
        assert sensitivity()==read(path)
    print(json.dumps(read(path)["veto"],indent=2))
