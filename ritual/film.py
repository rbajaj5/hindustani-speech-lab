"""Narrated timing case. --listen builds a separate private review cut, never published."""
import sys
import time
import subprocess
import json
from urdu.layout import *
from urdu.mix import read_audio, draw_caption, stamp
from .voice import LINES, WORK, file
from .compare import HERE, PRIVATE, read, sha
from replay import tape, scalar, POLICIES

private = "--listen" in sys.argv
D = WORK if private else Path("videos")
NAME = "ritual-listening" if private else "ritual-hindi"
D.mkdir(exist_ok=True,parents=True)
data = read(HERE/"results.json")
scores = read(HERE/"scores.json")
clips = {r["id"]:r for r in scores["rows"]}
assert data["scores"]==sha(HERE/"scores.json")
assert scores["frozen_sha256"]==sha(HERE/"frozen.json")
base = data["fixed"]
run = data["transfer"]
pool = run["routine"]
lost = run["lost_payload"]
veto = read(HERE/"veto.json")["veto"]["Fire2"]
pair = run["pairs"]["Fire2+Fire3"]
a,b,notice,issued,budget,*rest = row = tape("ritual:Fire2+Fire3",pair["versions"],3,"routine")
early,timer = scalar(row,*POLICIES["timer"])
final,queue = scalar(row,*POLICIES["queue"])
assert (early,final,notice,timer,b,queue)==(1,4,3833,4308,5750,6950)
assert pool["changes"]=={"stale -> silence":760,"stale -> intended_option":175}
assert base["choices"]["hold"]==48 and run["choices"]["match"]==9
assert veto["timer"]["intended_option"]==veto["queue"]["intended_option"]==2813
assert sum(r["routine"]["changes"].get("stale -> intended_option",0)>0 for r in run["pairs"].values())==1

events=[]
audio=[]
samples=[]
examples={"lamp":"Lamp1","lamp2":"Lamp4","fire":"Fire2","error":"Fire3"}
topics={"Lamp1":"दीपक यज्ञ","Lamp4":"गायत्री मंत्र","Fire2":"पेट और आग","Fire3":"अग्नि"}
def add(key):
    start=events[-1][1] if events else 0
    if key in LINES:
        path=file(key)
        desc=LINES[key]
    else:
        assert private
        path=PRIVATE/clips[key]["file"]
        assert sha(path)==clips[key]["sha256"]
        desc="[Hindi archival speech] "+clips[key]["option"]
    sample=read_audio(path)
    on=start+.35
    off=on+len(sample)/SR
    audio.append((on,off,key,desc))
    samples.append(sample)
    events.append((start,off+.42,key))


for label in LINES:
    if private and label in examples:
        add(examples[label])
    add(label)
frames=int(np.ceil(events[-1][1]*F))
clock0=next(s for s,_,key in events if key=="clock")
def rel(key):
    return next(s-clock0 for s,_,k in events if k==key)
cue_x=[0,rel("notice"),rel("later"),rel("counts")-2]
cue_y=[0,notice,b,queue]


def export():
    import wave
    mix=np.zeros(frames*(SR//F))
    entries=[]
    cues=[]
    for i,((s,e,k,line_),sample) in enumerate(zip(audio,samples,strict=True)):
        start=round(s*SR)
        mix[start:start+len(sample)]=sample
        entries.append(f"{i+1}\n{stamp(s)} --> {stamp(e)}\n{line_}\n")
        cues.append(dict(start=round(s,3),end=round(e,3),key=k,caption=line_,
                         source="Kokoro" if k in LINES else k))
    assert np.max(np.abs(mix))<1
    with wave.open(str(WORK/(NAME+".wav")),"wb") as out:
        out.setparams((1,2,SR,0,"NONE","not compressed"))
        out.writeframes((mix*32767).astype("<i2").tobytes())
    (D/(NAME+".srt")).write_text("\n".join(entries),encoding="utf8")
    (D/(NAME+".json")).write_text(json.dumps(cues,indent=2,ensure_ascii=False)+"\n",encoding="utf8")
    print(NAME,frames,frames/F,flush=True)


def hindi(im,x,y,s,size,color=GOLD,max_width=860):
    m=shape(s,size,FONTS/"Nirmala.ttc",1)
    assert m.width<max_width, (s, m.width)
    im.paste(color,(x,round(y-m.height/2),x+m.width,round(y-m.height/2)+m.height),m)


def heading(d,title,note):
    txt(d,78,198,title,68,WHITE,BOLD,1750)
    txt(d,82,284,note,36,SUB,REG,1750)


def lamp_art(d,x,y,scale,color):
    def arc(coords,start,end,thickness):
        bx,by,ex,ey=coords
        d.arc((x+bx*scale,y+by*scale,x+ex*scale,y+ey*scale),start,end,color,thickness)
    for r in [174,202,230]:
        arc((-r,-r,r,r),212,328,3)
    for i in range(2):
        for sgn in [-1,1]:
            points=[]
            for p in np.linspace(0,1,70):
                points.append((x+scale*((p-.5)*14+sgn*(45-17*i)*np.sin(np.pi*p)**1.1*p**.55),
                               y+scale*(-132+48*i+(144-48*i)*p)))
            d.line(points,fill=color,width=6)
    arc((-156,-37,156,158),0,180,8)
    line(d,x-156*scale,y+60*scale,x+156*scale,y+60*scale,color,7)
    for delta in [-1,1]:
        line(d,x+25*scale*delta,y+157*scale,x+62*scale*delta,y+191*scale,color,5)
    line(d,x-66*scale,y+191*scale,x+66*scale,y+191*scale,color,5)


def opening(im,d):
    txt(d,77,216,"When a lamp becomes a name",78,WHITE,BOLD,1338)
    txt(d,82,318,"Hindi ritual explanations and a playback queue",43,SUB,REG,1280)
    hindi(im,80,535,"दीपक",145)
    txt(d,505,503,"lamp",64,A,BOLD)
    txt(d,506,590,"or Deepak?",57,ALERT,SEMI)
    lamp_art(d,1486,537,1.19,GOLD)
    line(d,81,780,1838,780)
    txt(d,82,846,"2 teachers     /     4 lectures     /     16 clips     /     Bengali-to-Hindi verifier transfer",35,SUB,SEMI,1720)


def bands(d,title,note,rows):
    heading(d,title,note)
    for i,(tag,value,color) in enumerate(rows):
        y=432+i*157
        line(d,82,y-72,1837,y-72)
        txt(d,82,y,tag,33,color,BOLD,429)
        txt(d,545,y,value,43,WHITE,SEMI,1270)


def example(im,d,name):
    key=examples.get(name,name)
    row=clips[key]
    teacher="Shriram Sharma Acharya" if key.startswith("Lamp") else "Swami Akhandanand Saraswati"
    minutes,sec=divmod(int(row["start"]),60)
    txt(d,79,197,teacher,59,WHITE,BOLD,1560)
    txt(d,82,280,f"{key}    /    source {minutes:02}:{sec:02}    /    "+("original Hindi audio" if name in clips else "lecture excerpt"),34,SUB,MONO)
    hindi(im,81,413,topics[key],82)
    txt(d,1826,415,"DRAFT GLOSS   /   GPU OUTPUT",28,SUB,MONO,730,"rm")
    for i,(label,body,color) in enumerate([("Intended",row["option"],A),("Model",row["english"],ALERT)]):
        y=605+i*170
        line(d,80,y-77,1834,y-77)
        txt(d,81,y,label,34,color,BOLD,319)
        txt(d,414,y,body,50,WHITE,SEMI,1412)


def reading(im,d,key):
    if key=="grammar":
        heading(d,"One sound, two grammatical roles","Kumārila Bhaṭṭa   /   Ślokavārttika, Perception 49   /   First line")
        hindi(im,82,417,"दीपप्रभा यथा",65,WHITE)
        hindi(im,537,417,"तस्मिन् विनश्यति",65,GOLD)
        hindi(im,1160,417,"विनश्यति ।",65,A)
        for x,word,role,gloss,color in [
            (82,"dīpaprabhā yathā","Subject + comparison","just as the lamp’s light",WHITE),
            (537,"tasmin vinaśyati","Locative absolute","when the lamp goes out",GOLD),
            (1160,"vinaśyati","Main verb","disappears",A)]:
            txt(d,x,515,word,39,color,SEMI)
            txt(d,x,610,role,31,SUB,REG)
            txt(d,x,677,gloss,37,color,BOLD,423 if x==82 else 590)
        line(d,82,761,1837,761)
        txt(d,82,833,"What would a transcript lose if it deleted the repeated word?",45,WHITE,SEMI)
        return
    if key=="gayatri":
        heading(d,"The verse named in the Hindi instruction","Gāyatrī   /   Rigveda 3.62.10   /   Text without accent marks")
        rows=[("तत्सवितुर्वरेण्यं भर्गो देवस्य धीमहि ।","tat savitur vareṇyaṃ bhargo devasya dhīmahi"),
              ("धियो यो नः प्रचोदयात् ॥","dhiyo yo naḥ pracodayāt")]
        gloss=("We meditate on the radiant splendor of the god Savitṛ.",
               "May he inspire our thoughts.")
    else:
        heading(d,"What disappears when a lamp goes out?","Kumārila Bhaṭṭa   /   Ślokavārttika, Perception 49   /   A separate comparison")
        rows=[("दीपप्रभा यथा तस्मिन् विनश्यति विनश्यति ।","dīpaprabhā yathā tasmin vinaśyati vinaśyati"),
              ("तथा बहिर्गताप्येषा मूलच्छेदाद्विनश्यति ॥४९॥","tathā bahirgatāpy eṣā mūlacchedād vinaśyati")]
        gloss=("As lamplight vanishes when the lamp goes out, so the outward activity",
               "of a sense ceases when cut off from its source.")
    for i,(dev,roman) in enumerate(rows):
        y=389+i*181
        hindi(im,82,y,dev,60,GOLD,1720)
        txt(d,82,y+78,roman,38,WHITE,REG)
    line(d,82,710,1837,710)
    for i,s in enumerate(gloss):
        txt(d,82,774+i*59,s,42,A,SEMI,1710)


def timeline(d,t):
    ms=float(np.interp(t-clock0,cue_x,cue_y))
    heading(d,"Same delay, different decision","Fire 3 to Fire 2   /   Schedule 3   /   Slowed replay   /   1.20 s wait after each eligible clip")
    x=lambda u: 510+u/7400*1300
    txt(d,82,392,f"{ms/1000:.3f} s",54,GOLD,MONO)
    detail=next(text for at,text in [(queue,"Queue starts Fire 2 • 2.642 s later"),
                (b,"Replacement ready • begin the same 1.2 s wait"),(timer,"Timer starts the superseded passage"),
                (notice,"Update notice received • queue cancels old start"),
                (issued,"Editor changes selection • notice in transit"),(a,"First passage is ready"),(0,"Waiting for the first passage")] if ms>=at)
    txt(d,510,389,detail,39,WHITE,SEMI,1310)
    for i in range(8):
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
        line(d,x(0),yy,x(7400),yy,EDGE,5)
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
    comparing=key=="veto"
    q=veto if comparing else pool
    heading(d,"Withhold the stomach / house example" if comparing else "Where did the stale starts go?",
            "24,576 matched schedules per policy   /   "+("Post hoc Fire 2 veto" if comparing else "Transferred verifier, routine timing"))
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
                line(d,u+148,y,u+148+count*258/21000,y,color,15)
        change=q["queue"][name]-q["timer"][name]
        txt(d,1810,y,f"{change:+,}" if change else "0",38,GOLD if i==2 else WHITE,MONO,198,"rm")
    txt(d,82,866,"Final match = selected the intended option on time. It does not certify the raw translation.",31,SUB,REG)


def frame(k):
    t=k/F
    start,end,key=next(s for s in events if s[0]<=t<s[1])
    name=("01   /   HINDI" if key in ("opening","source","lamp","lamp2","fire") or key in clips else
          "02   /   TRANSFER" if key in ("transfer","port","error","check") else
          "03   /   PLAYBACK" if key in ("notice","clock","later") else "04   /   RESULT")
    context=key in ("gayatri","verse","grammar")
    im=(bg("01   /   SANSKRIT","READING NOTE   /   NOT TEST DATA") if context else
        bg(name,"PRIVATE LISTENING CUT" if private else "ARCHIVAL INPUT   /   ENGLISH NARRATION"))
    d=ImageDraw.Draw(im)
    if key=="opening":
        opening(im,d)
    elif key=="source":
        bands(d,"What was recorded?","Two public lecture collections • Not a live ceremony or a population study",[
            ("Shriram Sharma Acharya","Lamp offering and materials for a fire offering",GOLD),
            ("Akhandanand Saraswati","Peace invocation and the symbolism of fire",A),
            ("Scope","Hindi explanations, not Sanskrit recitation",B)])
    elif key in examples or key in clips:
        example(im,d,key)
    elif context:
        reading(im,d,key)
    elif key=="check":
        bands(d,"Why zero stale starts can mislead","Fixed verifier  /  At least 0.70 in each direction, for exactly one option",[
            ("48 decisions","16 clips, each paired with 3 other choices",B),
            ("0 accepted","All 48 decisions withheld",ALERT),
            ("Both policies","No playback on any of 24,576 schedules",GOLD)])
    elif key=="transfer":
        bands(d,"Train on Bengali, test on Hindi","Frozen speech translator and English entailment model • RTX 5070 Ti Laptop",[
            ("Bengali source","12 recordings, 24 clip-to-option labels",A),
            ("Three features","Lower score, higher score, English word overlap",B),
            ("Hindi test","One frozen logistic rule • no Hindi fitting",GOLD)])
    elif key=="port":
        bands(d,"A Haskell gradient in PyTorch","Vlad Firoiu   /   hs-nn   /   GenericTensor.hs   /   MIT   /   gradMV only",[
            ("Forward","scores = matrix × weights",GOLD),
            ("Backward","weight gradient = transposed matrix × signal",B),
            ("CUDA check","0 maximum error for both gradients • one test",A)])
    elif key in ("clock","notice","later"):
        timeline(d,t)
    elif key in ("counts","price","veto"):
        results(d,key)
    elif key=="end":
        bands(d,"Two tests for every message","Hindi lectures • English choices • Simulated editing and playback",[
            ("Meaning","Was the intended sense preserved?",GOLD),
            ("Timing","Is this still the editor’s latest choice?",A),
            ("Next check","Independent Hindi review before playback",B)])
        txt(d,81,869,"Source links and timestamps: github.com/rbajaj5/hindustani-speech-lab/tree/main/ritual",29,SUB,REG,1700)
    draw_caption(d,t,audio,LINES if key in LINES else clips)
    line(d,0,H-4,int(W*k/frames),H-4,A,8)
    return im


def render():
    export()
    if not private:
        im=bg("HINDI    /    PLAYBACK","RESEARCH FILM")
        d=ImageDraw.Draw(im)
        opening(im,d)
        d.polygon([(87,964),(87,1024),(134,994)],fill=GOLD)
        txt(d,176,990,"Watch the narrated experiment",44,WHITE,BOLD)
        txt(d,1828,990,f"{frames//F//60}:{frames//F%60:02}    /    English captions",36,SUB,SEMI,620,"rm")
        im.resize((1280,720),Image.Resampling.LANCZOS).save(D/"ritual-preview.png")
    if "--preview" in sys.argv:
        for i,(on,off,key) in enumerate(events):
            frame(round((on+off)/2*F)).resize((960,540)).save(WORK/(key+".png"))
        return
    now=time.perf_counter()
    p=subprocess.Popen(["ffmpeg","-y","-v","error","-f","rawvideo","-pix_fmt","rgb24","-s","1920x1080",
        "-r",str(F),"-i","-","-i",str(WORK/(NAME+".wav")),"-c:v","libx264","-threads","5","-preset","veryfast",
        "-crf","17","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-movflags","+faststart",
        "-metadata","title=Hindi ritual explanations | When a lamp becomes a name",
        str(D/(NAME+".mp4"))],stdin=subprocess.PIPE)
    try:
        last=None
        for k in range(frames):
            t=k/F
            a,b,name=next(q for q in events if q[0]<=t<q[1])
            # Draw the moving scheduler at full frame rate.
            state=(name,round(t*F) if name in ("clock","notice","later")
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
