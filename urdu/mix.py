"""Narration and recorded-clip utilities for the speech comparisons."""
import json
import wave
from scipy.signal import resample_poly

from .layout import *

def read_audio(path):
    with wave.open(str(path)) as wav:
        assert wav.getsampwidth()==2 and wav.getnchannels()==1
        a=np.frombuffer(wav.readframes(wav.getnframes()),"<i2").astype(float)/32768
        a=resample_poly(a,SR//wav.getframerate(),1)
    # No time stretching, denoising, or speech replacement.
    active=a[np.abs(a)>.012]
    scale=min(.91/np.abs(a).max(), .17/np.sqrt((active*active).mean()))
    return a*scale

def draw_wave(d,vals,x,y,w,h,color,fill):
    for i,v in enumerate(vals):
        xx=x+i*8
        length=max(2,round(v*h*.5))
        line(d,xx,y-length,xx,y+length,color if i/len(vals)<fill else "#44616b",5)
    if 0<fill<1:
        xx=round(x+w*fill)
        line(d,xx,y-h*.55,xx,y+h*.55,WHITE,3)


def stamp(t):
    ms=round(t*1000)
    return f"00:{ms//60000:02}:{ms//1000%60:02},{ms%1000:03}"

def export_track(work, directory, name, timeline_path, audio, mix, lines, audio_path):
    with wave.open(str(work/(name+".wav")),"wb") as out:
        out.setparams((1,2,SR,0,"NONE","not compressed"))
        out.writeframes((mix*32767).astype("<i2").tobytes())
    entries=[]
    for i,(a,b,_,s) in enumerate(audio):
        entries.append(f"{i+1}\n{stamp(a)} --> {stamp(b)}\n{s}\n")
    (directory/f"{name}.srt").write_text("\n".join(entries),encoding="utf8")
    timeline=[dict(start_s=round(a,4),stop_s=round(b,4),
                   source="Kokoro" if n in lines else "Urdu archive: "+n,caption=s)
              for a,b,n,s in audio]
    (timeline_path).write_text(json.dumps(timeline,ensure_ascii=False,indent=2)+"\n",encoding="utf8")

def draw_caption(d,t,audio,lines):
    segment=next((s for a,b,n,s in audio if a-.11<=t<=b+.18 and n in lines),None)
    if not segment:
        return
    for size in (40,38,36,34,32):
        rows=[""]
        for word in segment.split():
            new=(rows[-1]+" "+word).strip()
            if d.textlength(new,font=font(size,REG))>1680:
                rows.append(word)
            else:
                rows[-1]=new
        if len(rows)<=2:
            break
    assert len(rows)<=2
    for j,s in enumerate(rows):
        txt(d,960,990+(j-(len(rows)-1)*.5)*51,s,size,WHITE,REG,1680,"mm")
