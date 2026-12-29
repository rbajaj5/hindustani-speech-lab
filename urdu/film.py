"""Narrated comparison. Source clips are played at their original speed."""
import subprocess
import time
import sys
from .layout import *
from .voice import LINES, ASSETS, WORK, file
from .mix import draw_wave, draw_caption, export_track, read_audio
from .compare import HERE, read, digest
from replay import tape, scalar, POLICIES, TRIALS

D = Path("videos")
D.mkdir(exist_ok=True)
NAME = "urdu-playback"
NAST = ASSETS/"NotoNastaliqUrdu.ttf"
scores = read(HERE/"scores.json")
clips = {c["file"][:-4]:c for c in scores["rows"]}
stats = read(HERE/"results.json")
assert stats["scores_sha256"] == digest(HERE/"scores.json")
pair = stats["pairs"]["Lucknow 1B+2B"]
a,b,notice,issued,budget,*rest = row = tape(pair["topic"], pair["versions"], 66, "routine")
early,timer = scalar(row,*POLICIES["timer"])
final,queue = scalar(row,*POLICIES["queue"])
assert (early,final,notice,timer,b,queue) == (1,4,2902,3192,4575,5775)
pool = stats["routine"]["pooled"]
lost = stats["lost_payload"]["pooled"]
assert pool["changes"] == {"stale -> silence":926,"stale -> intended_option":386}
assert lost["timer"]["intended_option"] == lost["queue"]["intended_option"] == 3014
assert all((g["picks"][k] == k) == label.endswith("B")
           for name,g in stats["pairs"].items()
           for k,label in enumerate(name.split()[-1].split("+")))
assert len(stats["pairs"])*TRIALS == 12288


def audio_path(key):
    if key in LINES:
        return file(key)
    path=Path("private/urdu")/clips[key]["file"]
    assert digest(path)==clips[key]["sha256"]
    return path


@lru_cache(None)
def sound(key):
    return read_audio(audio_path(key))


@lru_cache(None)
def peaks(key,n=212):
    data=sound(key)
    rms=np.sqrt(np.mean(data[:n*(len(data)//n)].reshape(n,-1)**2,axis=1))
    return (rms/max(.0001,rms.max()))**.65


events=[]
audio=[]
def add(*names):
    for key in names:
        start=events[-1][1] if events else 0
        on=start+(.50 if key not in LINES else .21)
        off=on+len(sound(key))/SR
        desc=LINES[key] if key in LINES else "[Original Urdu, "+clips[key]["city"]+"] "+clips[key]["option"]
        audio.append((on,off,key,desc))
        events.append((start,off+(.60 if key not in LINES else .35),key))


add("open","setup","hyd","HYD1A","role","HYD1B","pass","lko","LKO2A","teach","LKO2B","house",
    "switch","clock","notice","extra","study","effect","split","loss","end")
clock0 = next(start for start,_,key in events if key=="clock")
def rel(t):
    return next(start-clock0 for start,_,key in events if key==t)
# Slow the scheduler to fit the explanations, not the speech recordings.
cue_x = [0,rel("notice"),rel("extra"),rel("study")-1.7]
cue_y = [0,notice,b,queue]
frames = int(np.ceil(events[-1][1]*F))
mix = np.zeros(frames*(SR//F))
for on,off,key,_ in audio:
    offset=round(on*SR)
    mix[offset:offset+len(sound(key))]=sound(key)
assert np.abs(mix).max()<.99


def heading(d,title,note):
    txt(d,78,194,title,68,WHITE,BOLD,1760)
    txt(d,82,280,note,36,SUB,REG,1750)


def intro(im,d,key):
    if key=="open":
        heading(d,"Can a correct translation arrive too late?",
                "Two Urdu talks from India   /   Real voices, simulated playback decisions")
    else:
        heading(d,"Eight excerpts, two recorded talks",
                "One talk per city. Venue labels tell us where, not how a whole city speaks.")
    for x,city,urdu,source,topic,col in [
        (80,"Hyderabad","حیدرآباد","Banjara Hills   /   2014","HYD1A",A),
        (995,"Lucknow","لکھنؤ","School opening   /   1993","LKO2B",B)]:
        line(d,x,365,x+840,365,col,4)
        txt(d,x,465,city,64,col,BOLD,490)
        rtl(NAST,im,x+828,458,urdu,68,WHITE,320)
        txt(d,x,558,source,36,SUB,REG)
        draw_wave(d,peaks(topic,103),x+7,717,818,186,col,1)
    txt(d,80,859,"URDU AUDIO    /    ENGLISH TRANSLATION    /    QUEUE SIMULATION",30,SUB,MONO)


def listening(im,d,key,t):
    matched=key.endswith("B")
    r=clips[key]
    col=A if key.startswith("HYD") else B
    on,off=next((s,e) for s,e,n,_ in audio if n==key)
    played=float(np.clip((t-on)/(off-on),0,1))
    if t>=on+.05 and t<off:
        label="ORIGINAL URDU"
    elif t<on+.05:
        label="LISTEN"
    else:
        label="ENGLISH GLOSS"
    txt(d,80,201,r["city"],71,col,BOLD)
    txt(d,84,288,key+"    /    "+label,30,SUB,MONO)
    rtl(NAST,im,1832,222,r["urdu"],70,WHITE,1080)
    draw_wave(d,peaks(key),117,430,1696,172,col,played)
    line(d,80,570,1840,570)
    txt(d,82,631,"ENGLISH GLOSS",28,SUB,MONO)
    txt(d,82,703,r["option"],51,WHITE,SEMI,1700)
    if t>=off:
        txt(d,82,811,"MODEL OUTPUT",28,SUB,MONO)
        txt(d,387,810,r["english"],41,A if matched else ALERT,SEMI,1420)
    else:
        txt(d,82,810,"Audio at original speed",32,SUB,REG)
    if on-.1<=t<=off+.18:
        txt(d,960,991,"[Urdu]  "+r["option"],40,WHITE,REG,1720,"mm")


def translation(im,d,key):
    item={"hyd":"HYD1A","role":"HYD1A","pass":"HYD1B","lko":"LKO2A","teach":"LKO2A","house":"LKO2B"}[key]
    r=clips[item]
    col=A if item.startswith("HYD") else B
    if key in ("hyd","lko"):
        heading(d,r["city"],"Archival Urdu   /   "+("Banjara Hills" if key=="hyd" else "Lucknow, Uttar Pradesh"))
        rtl(NAST,im,1820,494,r["urdu"],104,WHITE,1620)
        draw_wave(d,peaks(item),117,750,1696,176,col,1)
        return
    title={"role":"Who is the father?","pass":"A match in both directions",
           "teach":"An open question became yes or no","house":"The second question survived"}[key]
    heading(d,title,r["city"]+"    /    "+item+"    /    English meaning check against two prepared choices")
    for i,(label,text,color) in enumerate([("ENGLISH GLOSS",r["option"],WHITE),("SEAMLESSM4T",r["english"],col if item.endswith("B") else ALERT)]):
        line(d,82,367+176*i,1836,367+176*i)
        txt(d,82,449+176*i,label,30,SUB,MONO)
        txt(d,457,446+176*i,text,53,color,BOLD,1372)
    line(d,82,720,1836,720)
    score=min(r["scores"][r["id"]])
    txt(d,82,817,"Lower of two entailment scores",36,SUB,REG)
    txt(d,699,817,f"{score:.3f}    /    cutoff  0.700",37,WHITE,MONO)
    txt(d,1836,817,"ELIGIBLE" if score>=.7 else "WITHHELD",45,A if score>=.7 else ALERT,BOLD,416,"rm")


def choice(d):
    heading(d,"An editor changes the selection",
            "Two separate passages from the same Lucknow recording. Both passed the meaning check.")
    for y,code,tag,col in [(438,"LKO1B","01    FIRST SELECTION",B),(670,"LKO2B","02    REPLACEMENT",A)]:
        line(d,81,y-76,1838,y-76)
        txt(d,82,y-18,tag,30,col,MONO)
        txt(d,82,y+62,clips[code]["option"],57,WHITE,BOLD)
    txt(d,82,858,"SIMULATED EDIT    /    NOT A CORRECTION BY THE SPEAKER",30,GOLD,MONO)


def timeline(d,t):
    ms=float(np.interp(t-clock0,cue_x,cue_y))
    heading(d,"Same delay, different decision","Lucknow   /   Matched schedule 66   /   Slowed replay   /   1.20 s wait after each eligible clip")
    x=lambda u: 510+u/6200*1300
    txt(d,82,392,f"{ms/1000:.3f} s",54,GOLD,MONO)
    detail=next(text for at,text in [(queue,"Queue starts the house question • 2.583 s later"),
                (b,"Replacement ready • begin the same 1.2 s wait"),(timer,"Timer starts the superseded passage"),
                (notice,"Update notice received • queue cancels old start"),
                (issued,"Editor changes selection • notice in transit"),(a,"First passage is ready"),(0,"Waiting for the first passage")] if ms>=at)
    txt(d,510,389,detail,39,WHITE,SEMI,1310)
    for i in range(7):
        u=x(i*1000)
        line(d,u,478,u,784,EDGE,2)
        txt(d,u,841,f"{i}s",30,SUB,MONO,98,"mm")
    for yy,label,play,col in [(546,"Timer",timer,ALERT),(722,"Queue-aware",queue,A)]:
        txt(d,81,yy-23,label,41,WHITE,BOLD)
        status="Waiting"
        if ms>=play:
            status="Stale start" if play==timer else "Final match"
        elif play==queue and ms>=notice and ms<b:
            status="Old start blocked"
        elif ms>=a:
            status="1.2 s wait"
        txt(d,81,yy+32,status,32,col if ms>=play or status=="Old start blocked" else SUB,SEMI)
        line(d,x(0),yy,x(6200),yy,EDGE,5)
        if ms>=a:
            line(d,x(a),yy,x(min(ms,timer if play==timer else notice)),yy,B,17)
        if play==queue and ms>=notice:
            line(d,x(notice),yy,x(min(b,ms)),yy,GOLD,6)
            if ms>=b:
                line(d,x(b),yy,x(min(ms,queue)),yy,A,17)
        if ms>=play:
            px=x(play)
            d.ellipse((px-13,yy-13,px+13,yy+13),fill=col)
            txt(d,px,yy-51,f"{play/1000:.3f}",30,col,MONO,145,"mm")
    if ms>=notice:
        line(d,x(notice),478,x(notice),783,GOLD,3)
        txt(d,x(notice)-18,635,"NOTICE",26,GOLD,MONO,145,"rm")
    line(d,x(ms),526,x(ms),786,WHITE,3)

def results(d,key):
    comparing=key=="loss"
    q=lost if comparing else pool
    heading(d,"When every replacement is lost" if comparing else "Where did the stale starts go?",
            "12,288 matched schedules per policy   /   "+("All replacement payloads lost" if comparing else "Routine simulated timing"))
    for x,title,c in [(82,"PLAYBACK OUTCOME",SUB),(651,"TIMER",B),(1110,"QUEUE-AWARE",A),(1650,"CHANGE",WHITE)]:
        txt(d,x,389,title,29,c,MONO,390)
    for i,(label,name) in enumerate([("Stale at start","stale"),("Final option match","intended_option"),
                                     ("No start by 9.5 s","silence"),("Revised after start","revised_later")]):
        y=470+100*i
        line(d,80,y-46,1837,y-46)
        txt(d,82,y,label,38,WHITE,SEMI,509)
        for j,(policy,color) in enumerate([("timer",B),("queue",A)]):
            u=652+460*j
            count=q[policy][name]
            txt(d,u,y,f"{count:,}",37,color,MONO,129)
            line(d,u+148,y,u+406,y,EDGE,15)
            if count:
                line(d,u+148,y,u+148+count*258/8000,y,color,15)
        change=q["queue"][name]-q["timer"][name]
        txt(d,1810,y,f"{change:+,}" if change else "0",38,GOLD if i==2 else WHITE,MONO,198,"rm")
    txt(d,82,866,"Wrong current choices: 0 in both arms. A matching choice does not certify the translation.",31,SUB,REG)


def summary(im,d,key):
    if key=="study":
        heading(d,"From speech to a playback decision",
                "RTX 5070 Ti Laptop GPU   /   SeamlessM4T v2 + DeBERTa   /   CUDA replay checked on CPU")
        for i,(n,label,body) in enumerate([("8","Urdu clips","4 per recording"),("12","Clip pairs","6 within each talk"),
                                            ("1,024","Schedules per pair","Same clocks for both policies")]):
            x=80+595*i
            line(d,x,385,x+541,385,B,5)
            txt(d,x,501,n,97,B,BOLD)
            txt(d,x,618,label,45,WHITE,SEMI,565)
            txt(d,x,699,body,34,SUB,REG,555)
        txt(d,80,844,"12,288 schedules per policy in each timing test. Only two source talks.",40,WHITE,SEMI)
    else:
        heading(d,"Check meaning. Then check freshness.",
                "A simulated editor, not a live interpreting system. No city or dialect ranking.")
        for i,(label,body,c) in enumerate([("Meaning","Does the English choice preserve the Urdu?",B),
                                          ("Freshness","Is this still the selection the editor wants?",A),
                                          ("Fallback","If nothing plays, signal the wait and ask for a retry.",GOLD)]):
            y=420+i*132
            line(d,81,y-60,1837,y-60)
            txt(d,82,y,label,44,c,BOLD)
            txt(d,471,y,body,42,WHITE,SEMI,1348)
        txt(d,81,820,"Internet Archive   /   Standard Bearers Academy, Hyderabad (PDM)   ·   A. H. Ali Nadwi, Lucknow (CC0)",29,SUB,REG,1750)
        txt(d,81,872,"Original Urdu audio   ·   Synthetic English narration   ·   github.com/rbajaj5/hindustani-speech-lab",29,SUB,REG,1750)


def frame(k):
    t=k/F
    start,stop,key=next(s for s in events if s[0]<=t<s[1])
    section=("01    /    LISTEN" if t<clock0 and key!="switch" else
             "02    /    PLAYBACK" if t<clock0+rel("study") else "03    /    EVIDENCE")
    im=bg(section,"REAL SPEECH    /    SIMULATED TIMING")
    d=ImageDraw.Draw(im)
    if key in ("open","setup"):
        intro(im,d,key)
    elif key in clips:
        listening(im,d,key,t)
    elif key in ("hyd","role","pass","lko","teach","house"):
        translation(im,d,key)
    elif key=="switch":
        choice(d)
    elif key in ("notice","clock","extra"):
        timeline(d,t)
    elif key in ("effect","split","loss"):
        results(d,key)
    else:
        summary(im,d,key)
    draw_caption(d,t,audio,LINES)
    line(d,0,H-4,int(W*k/frames),H-4,A,8)
    return im


def poster():
    im=bg("URDU    /    PLAYBACK", "REAL RECORDINGS    +    CUDA")
    d=ImageDraw.Draw(im)
    intro(im,d,"open")
    d.polygon([(87,964),(87,1024),(134,994)],fill=A)
    txt(d,176,990,"Watch the narrated comparison",44,WHITE,BOLD)
    txt(d,1828,990,f"{frames//F//60}:{frames//F%60:02}    /    English captions",36,SUB,SEMI,620,"rm")
    im.resize((1280,720),Image.Resampling.LANCZOS).save(D/"urdu-preview.png")


def render():
    export_track(WORK,D,NAME,D/"urdu-timeline.json",audio,mix,LINES,audio_path)
    print(frames,"frames", frames/F, "seconds")
    poster()
    if "--preview" in sys.argv:
        for k,(a,b,tagname) in enumerate(events):
            frame(round((a+b)/2*F)).resize((960,540)).save(WORK/f"urdu{k:02}.png")
        return

    now=time.perf_counter()
    p=subprocess.Popen(["ffmpeg","-y","-v","error","-f","rawvideo","-pix_fmt","rgb24","-s","1920x1080",
        "-r",str(F),"-i","-","-i",str(WORK/(NAME+".wav")),"-c:v","libx264","-threads","5","-preset","veryfast",
        "-crf","17","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-movflags","+faststart",
        "-metadata","title=Hyderabad and Lucknow | Can a correct translation arrive too late?",
        str(D/(NAME+".mp4"))],stdin=subprocess.PIPE)
    try:
        last=None
        for k in range(frames):
            t=k/F
            a,b,name=next(q for q in events if q[0]<=t<q[1])
            # Draw moving waveforms and the scheduler at full frame rate.
            state=(name,round(t*F) if name in clips or name in ("clock","notice","extra")
                   else int(t*8))
            if state!=last:
                pixels=frame(k).tobytes()
                last=state
            p.stdin.write(pixels)
            if k%720==0:
                print(k,frames,round(time.perf_counter()-now,1),"s",flush=True)
    finally:
        p.stdin.close()
        rc=p.wait()
    assert rc==0
    print("Render and encode seconds",round(time.perf_counter()-now,2))

if __name__=="__main__":
    render()
