"""Narrated timing case. --listen builds a separate private review cut, never published."""
import sys
import time
import subprocess
import json
import wave
from urdu.layout import *
from urdu.mix import read_audio, draw_caption, draw_wave, stamp
from .voice import LINES, WORK, file, BLIND
from .listen import AFTER, EXAMPLES, DATA, build
from .token import WORD, SAMPLE
from .repeat import GAP, LIMIT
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
human=build()
embedding=read(HERE/"embeddings.json")
assert all(sha(HERE/file_name)==value for file_name,value in embedding["metadata"]["hashes"].items())
tone=embedding["counts"]["pitch"]
assert [tone[k] for k in ("wave","block4","stem","stem_localized","stem_fixed")]==[11,2,24,23,24]
assert [embedding["counts"]["natural"][k] for k in ("wave","block4","stem")]==[1,0,2]
paired=[next(r for r in embedding["rows"] if r["input_sha256"]==human[name][0]["input_sha256"])
        for name in ("human_false","human_compare")]
assert paired[0]["results"]["stem"]["cost"]>embedding["cuts"]["stem"]>=paired[1]["results"]["stem"]["cost"]
warped=read(HERE/"warp.json")["test"]
check=read(HERE/"warp_check.json")["summary"]
tempo=read(HERE/"tempo.json")["summary"]
assert warped["baseline"]==sha(HERE/"blind.json")
assert check["first_run"]==sha(HERE/"warp.json") and check["cut"]==.055
assert tempo["prior"]==sha(HERE/"warp_check.json")
example_path=next(r for r in warped["rows"] if "path" in r)
assert example_path["input_sha256"]==human["human_stretch"][0]["input_sha256"]
assert example_path["dtw"]<=check["cut"]<example_path["rigid"]
assert human["human_false"][0]["dtw"]<=check["cut"]
dev,fresh=check["development"],check["follow_up"]
assert dev["stretch_retry"]["first"]==dev["stretch_retry"]["strict"]==11
assert dev["natural_repeat"]["first"]==3 and dev["natural_repeat"]["strict"]==0
assert dev["edited_distinct"]["strict"]==0 and fresh["natural"]["strict"]==1
assert sum(fresh[k]["strict"] for k in ("97","103","106"))==18
assert [sum(v[k] for v in tempo["groups"].values()) for k in ("n","rigid","strict")]==[24,8,11]
assert DATA["counts"]["natural_repeat"]=={"review":0,"pass":8}
assert DATA["counts"]["exact_retry"]["review"]==DATA["counts"]["gain_noise_retry"]["review"]==11
assert DATA["counts"]["edited_distinct"]["pass"]==6 and DATA["counts"]["stretch_retry"]["pass"]==11
labels={k:v[-1] for k,v in EXAMPLES.items()}
rep=read(HERE/"repeat.json")["test"]
probe=read(HERE/"probe.json")["rows"]
profiles=rep["profiles"]
delays=profiles["delayed"]
demo=delays["verse"]["example"]
assert rep["word"]==WORD and rep["sha256"][SAMPLE.name]==sha(SAMPLE)
assert [r["output"] for r in probe.values()]==["HOLD","TWO","TWO","TWO"]
assert demo["decisions"]["queue"]==[12,865] and demo["arrivals"][1][0]==358
assert delays["verse"]["counts"]["queue"]["exact"]==2939
assert all(delays[case]["counts"][arm]["exact"]==2939 for case in delays for arm in ("queue","deadline"))
sounds={"play_verse":"verse","play_retry":"retry"}
sound_labels={"play_verse":"[Synthetic voice] vinaśyati, vinaśyati","play_retry":"[Synthetic voice] vinaśyati"}
packet_keys=("packets","play_verse","again","play_retry","contrast","probe","arrival","wait","broken")
with wave.open(str(SAMPLE)) as sound:
    word_seconds=sound.getnframes()/sound.getframerate()


def released(key):
    import hashlib
    from scipy.signal import resample_poly
    trace=delays[sounds[key]]["example"]
    mask=trace["decisions"]["queue"][0]
    with wave.open(str(SAMPLE)) as f:
        assert f.getframerate()==24000
        token=f.readframes(f.getnframes())
    pcm=bytes(GAP*24*2).join([token for slot in str(mask) if slot!="0"])
    assert hashlib.sha256(pcm).hexdigest()==trace["pcm_sha256"]
    a=resample_poly(np.frombuffer(pcm,"<i2").astype(float)/32768,2,1)
    return a*(.86/np.max(np.abs(a)))


examples={"lamp":"Lamp1","lamp2":"Lamp4","fire":"Fire2","error":"Fire3"}
topics={"Lamp1":"दीपक यज्ञ","Lamp4":"गायत्री मंत्र","Fire2":"पेट और आग","Fire3":"अग्नि"}
def add(key):
    start=events[-1][1] if events else 0
    if key in LINES:
        path=file(key)
        desc=LINES[key]
    elif key in sounds:
        desc=sound_labels[key]
    elif key in human:
        desc=labels[key]
    else:
        assert private
        path=PRIVATE/clips[key]["file"]
        assert sha(path)==clips[key]["sha256"]
        desc="[Hindi archival speech] "+clips[key]["option"]
    sample=human[key][1] if key in human else released(key) if key in sounds else read_audio(path)
    on=start+.35
    off=on+len(sample)/SR
    audio.append((on,off,key,desc))
    samples.append(sample)
    events.append((start,off+.42,key))


for label in LINES:
    if private and label in examples:
        add(examples[label])
    add(label)
    if label in AFTER:
        add(AFTER[label])
    if label=="packets":
        add("play_verse")
    if label=="again":
        add("play_retry")
frames=int(np.ceil(events[-1][1]*F))
clock0=next(s for s,_,key in events if key=="clock")
def rel(key):
    return next(s-clock0 for s,_,k in events if k==key)
cue_x=[0,rel("notice"),rel("later"),rel("counts")-2]
cue_y=[0,notice,b,queue]


def export():
    mix=np.zeros(frames*(SR//F))
    entries=[]
    cues=[]
    for i,((s,e,k,line_),sample) in enumerate(zip(audio,samples,strict=True)):
        start=round(s*SR)
        mix[start:start+len(sample)]=sample
        entries.append(f"{i+1}\n{stamp(s)} --> {stamp(e)}\n{line_}\n")
        cues.append(dict(start=round(s,3),end=round(e,3),key=k,caption=line_,
                         source="Kokoro" if k in LINES else "Kokoro hf_alpha" if k in sounds else
                         "Su-srota train "+EXAMPLES[k][1] if k in human else k))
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
    txt(d,82,318,"Hindi translation and a Sanskrit repetition test",43,SUB,REG,1280)
    hindi(im,80,535,"दीपक",145)
    txt(d,505,503,"lamp",64,A,BOLD)
    txt(d,506,590,"or Deepak?",57,ALERT,SEMI)
    lamp_art(d,1486,537,1.19,GOLD)
    line(d,81,780,1838,780)
    txt(d,82,846,"16 Hindi clips    /    1 Sanskrit word    /    Can a queue tell repetition from a retry?",35,SUB,SEMI,1720)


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


def packet_view(im,d,key,elapsed,duration):
    if key=="contrast":
        heading(d,"Identical audio, different answers","Positions on time   /   Correct playback count out of 4,096 schedules per history")
        for x,label in [(82,"Policy"),(780,"Verse: keep two"),(1310,"Retry: keep one")]:
            txt(d,x,397,label,36,SUB,SEMI)
        for i,(k,label) in enumerate([("play_all","Play every delivery"),("content","Merge identical words"),("queue","Check source positions")]):
            y=512+i*142
            line(d,82,y-71,1837,y-71)
            txt(d,82,y,label,44,WHITE,SEMI,660)
            for x,c in [(780,"verse"),(1310,"retry")]:
                v=profiles["intact"][c]["counts"][k]
                txt(d,x,y,f"{v['exact']:,}",50,A if v["exact"] else ALERT,MONO)
                if not v["exact"]:
                    txt(d,x+70,y,"Missing word" if v["omission"] else "Extra word",35,ALERT,SEMI)
        return
    if key=="probe":
        heading(d,"The model kept the retry","Qwen3-4B-Instruct-2507   /   CUDA   /   Greedy text replies to one explicit rule")
        for x,label in [(82,"Source positions"),(625,"Qwen"),(1100,"Queue rule")]:
            txt(d,x,387,label,34,SUB,BOLD)
        for i,(k,pos,target) in enumerate([("hidden","Unknown","HOLD"),("two","4, 5","TWO"),
                                           ("reversed","5, 4","TWO"),("retry","4, 4","ONE")]):
            y=478+105*i
            answer=probe[k]["output"]
            line(d,82,y-52,1837,y-52)
            txt(d,82,y,pos,47,WHITE,SEMI)
            txt(d,625,y,answer,47,ALERT if answer!=target else WHITE,MONO)
            txt(d,1100,y,target,47,A,MONO)
            if answer!=target:
                txt(d,1450,y,"Extra word",39,ALERT,BOLD)
        return
    if key=="wait":
        heading(d,"What did waiting buy?","Delayed or lost positions   /   4,096 schedules per history   /   Decision time after both sounds arrive")
        for x,label in [(82,"Policy"),(733,"Right count"),(1100,"Held"),(1460,"Mean wait")]:
            txt(d,x,390,label,33,SUB,SEMI)
        for i,(k,label) in enumerate([("immediate","Check immediately"),("deadline","Wait to deadline"),("queue","Release when ready")]):
            v=delays["verse"]["counts"][k]
            assert v==delays["retry"]["counts"][k] and v["omission"]==v["extra"]==0
            y=491+i*122
            line(d,82,y-60,1837,y-60)
            color=A if k=="queue" else WHITE
            txt(d,82,y,label,44,color,BOLD,600)
            for x,value in zip([733,1100,1460],[f"{v['exact']:,}",f"{v['hold']:,}",f"{v['mean_extra_wait_ms']:.0f} ms"]):
                txt(d,x,y,value,44,color,MONO)
        diff=delays["verse"]["counts"]["deadline"]["mean_extra_wait_ms"]-v["mean_extra_wait_ms"]
        txt(d,82,855,f"Same counts in both histories. Early release saved {diff:.0f} ms on average, including holds.",35,GOLD,SEMI)
        return
    if key=="broken":
        bands(d,"What if the positions are wrong?","Fault injection   /   4,096 schedules for each affected history",[
            ("Missing positions",f"Queue held all {profiles['stripped']['verse']['counts']['queue']['hold']:,} in each history.",GOLD),
            ("Retry labeled 4, 5",f"Played an extra word {profiles['retry_renumbered']['retry']['counts']['queue']['extra']:,} times.",ALERT),
            ("Verse labeled 4, 4",f"Dropped an intended word {profiles['collision']['verse']['counts']['queue']['omission']:,} times.",ALERT)])
        return
    if key=="arrival":
        heading(d,"The sound arrives before its label","Verse   /   Simulated schedule 0   /   Slowed replay   /   1,200 ms deadline")
        now=min(LIMIT,round(LIMIT*elapsed/(duration*.92)))
        x=lambda ms: 501+ms*1.04
        for i,(at,header,pos,_) in enumerate(demo["arrivals"]):
            y=478+i*158
            txt(d,82,y,f"Delivery {i+1}",42,WHITE,BOLD)
            line(d,x(0),y,x(LIMIT),y,EDGE,7)
            if now>=at:
                line(d,x(at),y,x(min(now,header)),y,GOLD,13)
                txt(d,x(at),y-60,f"Audio {at}",30,GOLD,SEMI,205,"mm")
            if now>=header:
                line(d,x(header),y,x(now),y,A,13)
                txt(d,x(header),y+57,f"ID {pos} at {header}",31,A,SEMI,230,"mm")
        line(d,x(now),352,x(now),739,WHITE,3)
        txt(d,82,821,f"{now:,} ms",47,WHITE,MONO)
        ready=now>=demo["decisions"]["queue"][1]
        txt(d,502,821,"Play both at 865 ms" if ready else "Waiting for both positions",47,A if ready else GOLD,BOLD)
        return
    case="verse" if key in ("packets","play_verse") else "retry"
    trace=delays[case]["example"]
    heading(d,"Two words in the verse" if case=="verse" else "One word sent twice",
            "Same two audio payloads   /   One utterance   /   Positions assigned before transmission")
    picking=key in sounds
    mask=trace["decisions"]["queue"][0]
    for i,(_,_,p,_) in enumerate(trace["arrivals"]):
        x=82+i*862
        keep=str(i+1) in str(mask)
        begin=.35+i*(word_seconds+GAP/1000)
        active=picking and keep and begin<=elapsed<begin+word_seconds
        col=A if keep else ALERT
        line(d,x,380,x+758,380,col,6)
        txt(d,x,443,f"Delivery {i+1}     /     Position {p}",37,WHITE,SEMI)
        hindi(im,x,566,WORD,99,col if active else GOLD)
        txt(d,x,688,"Playing" if active else "Keep" if keep else "Skip retry",42,col,BOLD)
    line(d,82,765,1837,765)
    txt(d,82,842,"Playback: two occurrences" if mask==12 else "Playback: one occurrence",43,WHITE,BOLD)
    txt(d,1825,842,"Synthetic pronunciation",33,SUB,REG,630,"rm")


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


@lru_cache(None)
def envelope(key):
    signal=np.abs(human[key][1])
    return np.array([s.max() for s in np.array_split(signal,216)])/signal.max()


def warp_panel(d,elapsed):
    heading(d,"A copy slips out of sync","Gītā 4.40   /   Measured alignment of 192 ms of speech   /   Slowed down for display")
    txt(d,82,381,"Extra delay within the match (ms)",35,WHITE,SEMI)
    for j in (0,2,4,6):
        y=754-j*52
        line(d,154,y,1190,y,GOLD if not j else EDGE,3)
        txt(d,121,y,j,30,SUB,MONO,65,"rm")
    for j in range(5):
        x=154+j*259
        txt(d,x,801,f"{j*48}",31,SUB,MONO,95,"mm")
    txt(d,675,859,"Time in the original excerpt (ms)",31,SUB,SEMI,850,"mm")
    path=example_path["path"]
    end=next(e-s for s,e,k in events if k=="dtw_path")
    t=min(1,elapsed/(end*.8))
    points=[(154+i*1036/768,754-offset*13) for i,offset in path if i<=767*t]
    if len(points)>1:
        d.line(points,fill=A,width=6)
    x,y=points[-1]
    d.ellipse((x-10,y-10,x+10,y+10),fill=A)
    txt(d,1307,385,"Match cost",36,WHITE,BOLD)
    for i,(name,score,color) in enumerate([("Fixed delay",example_path["rigid"],GOLD),
                                           ("Time warping",example_path["dtw"],A)]):
        y=474+i*143
        txt(d,1307,y,name,33,color,SEMI)
        txt(d,1307,y+59,f"{score:.4f}",55,WHITE,MONO)
    line(d,1307,746,1826,746)
    txt(d,1307,801,"Lower = closer match",34,SUB)
    txt(d,1307,859,"Review at 0.055 or less",32,A)


def warp_counts(d,key):
    if key=="dtw_rates":
        title="Which clips triggered review?"
        note="Development set   /   We chose the 0.055 cutoff after seeing these scores."
        table=dev
        columns=[("rigid","Fixed  0.055"),("first","DTW  0.080"),("strict","DTW  0.055")]
        rows=[("stretch_retry","3% longer copy"),("natural_repeat","Natural repetition"),
              ("edited_distinct","Two distinct recordings"),("intentional_copy","Deliberate identical copy")]
    else:
        pitch=key=="dtw_tempo"
        title="Keep the pitch, change the tempo" if pitch else "A stricter test on eight new readings"
        note=("Pitch preservation enabled" if pitch else "Resampling changes pitch too") + "   /   384 ms excerpts   /   Review cutoff fixed at 0.055"
        table=tempo["groups"] if pitch else fresh
        columns=[("rigid","Fixed delay"),("strict","Time warping")]
        rows=[("97","3% shorter copy"),("103","3% longer copy"),("106","6% longer copy")]
        if pitch:
            table={**table,"total":{k:sum(g[k] for g in table.values()) for k in ("n","rigid","strict")}}
            rows.append(("total","All edited clips"))
        else:
            rows.append(("natural","Untouched readings"))
    heading(d,title,note)
    txt(d,82,378,"Clips sent to review",38,SUB,SEMI)
    for i,(_,label) in enumerate(columns):
        txt(d,1815-390*(len(columns)-1-i),378,label,34,SUB,SEMI,360,"rm")
    for j,(kind,label) in enumerate(rows):
        y=474+106*j
        line(d,82,y-53,1837,y-53)
        txt(d,82,y,label,41,WHITE,SEMI,830)
        for i,(method,_) in enumerate(columns):
            x=1815-390*(len(columns)-1-i)
            value=table[kind][method]
            intended=kind in ("natural_repeat","natural","edited_distinct","intentional_copy")
            col=(ALERT if value else A) if intended else (A if method=="strict" else WHITE)
            txt(d,x,y,f"{value} / {table[kind]['n']}",44,col,MONO,295,"rm")
    txt(d,82,871,"A flag on an untouched reading is a false alarm. No audio is deleted.",31,SUB)


def embedding_grid(d,elapsed):
    heading(d,"Which clips went to review?","Eight readings   /   The same pitch-preserving edits   /   One column per source")
    rows=embedding["rows"]
    sources=[r["source"] for r in rows if r["group"]=="natural"]
    lookup={(r["source"],r["ratio"]):r for r in rows if r["group"]!="resample"}
    end=next(e-s for s,e,k in events if k=="embedding_grid")
    for side,(name,tag) in enumerate([("Waveform","wave"),("Whisper  /  block 4","block4")]):
        left=411+side*742
        txt(d,left+328,373,name,35,WHITE,SEMI,632,"mm")
        for i,src in enumerate(sources):
            x=left+82*i
            txt(d,x+35,445,src,26,GOLD if src=="2072" else SUB,MONO,79,"mm")
            for j,(ratio,label) in enumerate([("natural","Original"),("97","3% shorter"),("103","3% longer"),("106","6% longer")]):
                y=491+j*78
                if side==0 and i==0:
                    txt(d,82,y+29,label,33,WHITE if j else GOLD,SEMI,290)
                r=lookup[src,ratio]
                flag=r["wave"]<=.055 if side==0 else r["results"][tag]["cost"]<=embedding["cuts"][tag]
                show=elapsed/end>.05+.38*side+.07*j
                color=(A if j else ALERT) if show and flag else EDGE
                d.rounded_rectangle((x,y,x+69,y+55),6,fill=color)
                if show:
                    txt(d,x+35,y+27,("!" if not j else "+") if flag else "·",37,BG if flag else SUB,BOLD,62,"mm")
    for x,label,col in [(82,"+  Edited clip flagged",A),(682,"!  Untouched clip flagged",ALERT),(1410,"·  Passed through",SUB)]:
        txt(d,x,852,label,32,col,SEMI)


def embedding_counts(d):
    heading(d,"What did the learned features add?","Same recordings   /   Review counts   /   Lower false alarms are better")
    for x,s in [(82,"Representation"),(887,"Pitch kept"),(1230,"Pitch changed"),(1580,"Untouched")]:
        txt(d,x,375,s,32,SUB,SEMI,310)
    for j,(key,name) in enumerate([("wave","Raw waveform"),("mel","Log-mel spectrum"),
                                    ("stem","Whisper convolutions"),("block4","Whisper block 4")]):
        y=470+j*100
        line(d,82,y-49,1837,y-49)
        txt(d,82,y,name,40,GOLD if key=="block4" else WHITE,SEMI,740)
        for x,group in [(887,"pitch"),(1230,"resample"),(1580,"natural")]:
            totals=embedding["counts"][group]
            count=totals[key]
            color=ALERT if group=="natural" and count else A if group=="natural" or key=="block4" else WHITE
            txt(d,x,y,f"{count} / {totals['n']}",40,color,MONO)
    txt(d,82,861,"Each feature has its own cutoff. The waveform comparison also uses a different search.",31,SUB)


def compare_ending(im,d,elapsed):
    heading(d,"Same voice, two endings","Su-śrotā   /   train 2072   /   Prathosh A P, IISc   /   CC BY 4.0   /   Excerpts")
    row,sound=human["human_compare"]
    split=row["first_end"]
    t=elapsed-.35
    for j,(start,end,label,color) in enumerate([(0,split,"Original",A),(split+.8,row["seconds"],"6% longer copy added",GOLD)]):
        y=456+j*225
        txt(d,82,y-42,label,34,color,SEMI,417)
        if not j:
            hindi(im,82,y+33,"युगे युगे",48,WHITE)
        else:
            txt(d,82,y+33,"Pitch preserved",34,WHITE)
        samples=np.abs(sound[round(start*SR):round(end*SR)])
        peak=samples.max()
        bars=[a.max()/peak for a in np.array_split(samples,976//8)]
        u=max(0,min((t-start)/(end-start),1))
        draw_wave(d,bars,553,y,976,147,color,u)
        if 0<=t-start<=end-start:
            x=553+976*u
            line(d,x,y-94,x,y+94,WHITE,4)
        score=paired[j]["results"]["stem"]["cost"]
        txt(d,1836,y-33,f"{score:.4f}",41,WHITE,MONO,242,"rm")
        txt(d,1836,y+31,"REVIEW" if j else "PASS",34,color,BOLD,242,"rm")
    txt(d,82,859,"Early Whisper features   /   Full recording scores   /   Review at 0.1120 or below",33,SUB)


new_run=read(HERE/"embedding_check.json")["summary"]
assert new_run["prior"]==sha(HERE/"embeddings.json") and new_run["cut"]==.05
assert new_run["counts"]["pitch"]==dict(n=24,wave=17,wave_located=17,fixed=23,cost=24,cost_located=24)
assert new_run["counts"]["natural"]==dict(n=8,wave=0,fixed=1,cost=1)
assert sum(r["results"]["stem"]["cost"]<=.05 for r in embedding["rows"] if r["group"]=="natural")==0
assert sum(r["results"]["stem"]["cost"]<=.05 and r["results"]["stem"]["overlap"]>=.5
           for r in embedding["rows"] if r["group"]=="pitch")==22


def new_comparison(d):
    heading(d,"Does that cutoff transfer?","8 different readings   /   3 pitch-preserving edits per reading   /   Early feature cutoff held at 0.0500")
    for x,label in [(82,"Method"),(1080,"Edits flagged"),(1480,"False alarms")]:
        txt(d,x,377,label,34,SUB,SEMI)
    for i,(method,label) in enumerate([("wave","Waveform with time warping"),
              ("fixed","Early features, fixed delay"),("cost","Early features with time warping")]):
        y=479+119*i
        line(d,82,y-59,1834,y-59)
        txt(d,82,y,label,42,WHITE,SEMI,935)
        sent=new_run["counts"]["pitch"][method]
        fp=new_run["counts"]["natural"][method]
        txt(d,1080,y,f"{sent} / 24",43,A,MONO)
        txt(d,1480,y,f"{fp} / 8",43,ALERT if fp else A,MONO)
    txt(d,83,851,"One extra flag from time warping. The false alarm was on recording 1015.",35,GOLD,SEMI)


def embedding_panel(im,d,key,elapsed):
    if key=="embedding_intro":
        bands(d,"Compare speech patterns instead of samples","Whisper medium   /   GPU   /   No text, word positions or message IDs",[
            ("Input","The same 8 recordings and 24 pitch-preserving edits",WHITE),
            ("Representation","A learned vector every 10 milliseconds",A),
            ("Decision","Match two short sequences, then review or pass",GOLD)])
    elif key=="embedding_grid":
        embedding_grid(d,elapsed)
    elif key=="embedding_early":
        embedding_counts(d)
    elif key=="embedding_pair":
        heading(d,"Would the original pass?","Listen for the ending   /   One reader   /   Su-śrotā train 2072")
        hindi(im,82,450,"युगे युगे",96,GOLD,960)
        txt(d,82,602,"First, an untouched recording.",51,A,BOLD)
        txt(d,82,720,"Then, a copy of 384 ms near the end.",49,WHITE,SEMI)
        txt(d,82,836,"The copy is 6% longer. The detector never sees the edit location.",35,SUB)
    elif key=="embedding_reason":
        bands(d,"Was time warping responsible?","Early Whisper features   /   Same cutoff   /   24 pitch-preserving edits",[
            ("Constant delay","24 clips flagged",B),
            ("Dynamic time warping","24 flagged, but only 23 matches located the edit",A),
            ("Untouched readings","Both methods sent 2 of 8 to review",ALERT)])
    elif key=="embedding_strict":
        bands(d,"Try a stricter cutoff","Exploratory   /   Chosen after looking at these eight recordings",[
            ("Early features","Review at 0.0500 instead of 0.1120",GOLD),
            ("Copies located","22 of 24 pitch-preserving edits",A),
            ("False alarms","0 of 8 untouched readings",A)])
    else:
        assert key=="embedding_check"
        new_comparison(d)


fusion=read(HERE/"fusion_result.json")
assert all(sha(HERE/src)==value for src,value in fusion["provenance"].items())
replay_counts=fusion["replay"]["counts"]
assert replay_counts["fused"]==dict(flagged=24,located=24,false_alarms=0)
assert replay_counts["both"]["flagged"]==17 and fusion["config"]["minimum_median"]==.70
untouched=next(r for r in fusion["replay"]["rows"] if r["source"]==1015 and r["ratio"]==100)
hardest=min((r for r in fusion["replay"]["rows"] if r["ratio"]!=100),key=lambda r:r["median"])
assert untouched["input_sha256"]==human["human_1015"][0]["input_sha256"]


def fusion_scores(d,elapsed):
    heading(d,"How similar are the two passages?","Seven overlapping 60 ms pieces    /    Higher correlation means a closer match")
    duration=next(e-s for s,e,k in events if k=="fusion_scores")
    for j,(r,tag) in enumerate(((untouched,"Original"),(hardest,"Edited copy"))):
        y=536+j*251
        txt(d,82,y-98,tag,43,WHITE,SEMI,350)
        txt(d,82,y-39,"Train "+str(r["source"]),32,SUB,MONO)
        for i,score in enumerate(r["peaks"]):
            x=475+i*134
            u=min(1,max(0,(elapsed/duration-.22*j-.028*i)*12))
            line(d,x,y,x+98,y,EDGE,4)
            if u:
                col=A if score>=.70 else SUB
                d.rectangle((x,y-155*score*u,x+98,y),fill=col)
                txt(d,x+48,y+37,f"{score:.2f}",31,WHITE,MONO,112,"mm")
        line(d,444,y-108.5,1410,y-108.5,GOLD,4)
        if u==1:
            txt(d,1480,y-113,f"Median  {r['median']:.3f}",39,WHITE,MONO,365)
            txt(d,1480,y-42,"REVIEW" if r["decisions"]["fused"] else "PASS",42,GOLD if j else A,BOLD)
    txt(d,82,877,"Gold line: 0.70   /   Cutoff chosen on this replay   /   Whisper flagged both clips",30,GOLD)


def fusion_counts(d,fresh):
    results=fusion["fresh" if fresh else "replay"]["counts"]
    title="Eight more readings, same rule" if fresh else "Can we keep all 24 copies in review?"
    note="Separate recordings   /   No further tuning" if fresh else "Replay of the previous set   /   Cutoff tuned here"
    heading(d,title,note+"   /   Three pitch-preserving edits per recording")
    for x,label in ((82,"Review rule"),(1100,"Edits flagged"),(1490,"False alarms")):
        txt(d,x,386,label,34,SUB,SEMI)
    for j,(method,label) in enumerate([("wave","Waveform alone"),("embedding","Whisper features alone"),
                                       ("both","Both original flags required"),("fused","Whisper, then local waveform")]):
        y=478+101*j
        line(d,82,y-49,1837,y-49)
        val=results[method]
        txt(d,82,y,label,41,GOLD if j==3 else WHITE,SEMI,945)
        txt(d,1100,y,f"{val['flagged']} / 24",43,A if j==3 else WHITE,MONO)
        txt(d,1490,y,f"{val['false_alarms']} / 8",43,ALERT if val["false_alarms"] else A,MONO)
    txt(d,82,872,"Review holds the whole clip. No words are automatically removed.",32,SUB)


def fusion_panel(im,d,key,elapsed):
    if key in ("fusion_intro","human_1015"):
        heading(d,"Why did Whisper flag this reading?","Unedited ending   /   Su-śrotā train 1015   /   Prathosh A P, IISc   /   CC BY 4.0")
        hindi(im,82,435,"प्रतितिष्ठति प्रतितिष्ठति",79,GOLD,1150)
        txt(d,1837,432,"LISTEN NEXT" if key=="fusion_intro" else "ORIGINAL AUDIO",35,A,MONO,510,"rm")
        t=0 if key=="fusion_intro" else min(1,max(0,(elapsed-.35)/human["human_1015"][0]["seconds"]))
        draw_wave(d,envelope("human_1015"),86,626,1728,249,A,t)
        txt(d,82,832,f"Embedding cost {untouched['embedding']:.4f}   /   Review at 0.0500 or less   /   No copy was inserted",35,WHITE,SEMI)
    elif key=="fusion_rule":
        bands(d,"Check the same two passages","No transcript, word positions or message identifiers",[
            ("1   Find a candidate","Whisper features: cost at most 0.05",B),
            ("2   Compare sound","Seven short waveform checks near the match",A),
            ("3   Ask for review","At least four correlations of 0.70 or higher",GOLD)])
    elif key=="fusion_scores":
        fusion_scores(d,elapsed)
    else:
        assert key in ("fusion_replay","fusion_fresh")
        fusion_counts(d,key=="fusion_fresh")


def blind_panel(im,d,key,elapsed):
    if key=="blind_intro":
        heading(d,"Did the reader say it twice?","A Sanskrit listening test    /    No transcript, positions or message IDs")
        hindi(im,82,446,"विनश्यति विनश्यति",108,GOLD,1450)
        txt(d,83,602,"Can the waveform clear a false alarm?",51,WHITE,SEMI)
        draw_wave(d,envelope("human_retry"),86,769,1728,188,A,.5)
    elif key.startswith("fusion_") or key=="human_1015":
        fusion_panel(im,d,key,elapsed)
    elif key=="human_compare":
        compare_ending(im,d,elapsed)
    elif key.startswith("embedding_"):
        embedding_panel(im,d,key,elapsed)
    elif key in human:
        row,signal=human[key]
        _,src,title,term,_=EXAMPLES[key]
        edited=key in ("human_retry","human_stretch")
        dtw=key in ("human_stretch","human_false")
        heading(d,title,("Edited retry   /   " if edited else "Human reading   /   ")+
                "Su-śrotā   /   Prathosh A P, IISc   /   CC BY 4.0   /   train "+src)
        u=min(1,max(0,(elapsed-.35)*SR/len(signal)))
        hindi(im,85,435,term,76,GOLD,1070)
        col=ALERT if edited or dtw else A
        outcome="FALSE ALARM" if key=="human_false" else "DTW REVIEW" if dtw else "REVIEW" if edited else "PASS"
        txt(d,1835,436,outcome,49,col,BOLD,425,"rm")
        draw_wave(d,envelope(key),86,630,1728,250,col,u)
        line(d,85+1728*u,490,85+1728*u,774,WHITE,3)
        txt(d,82,838,f"{u*len(signal)/SR:.1f} / {len(signal)/SR:.1f} s",35,WHITE,MONO)
        if dtw:
            r=example_path if edited else row
            explanation=f"Fixed cost {r['rigid']:.4f}   /   DTW cost {r['dtw']:.4f}   /   review at 0.055 or less"
        else:
            explanation=f"Whole clip   /   strongest match {row['peak']:.4f}   /   review at 0.995"
        txt(d,1838,837,explanation,34,SUB,SEMI,1300,"rm")
    elif key=="dtw_path":
        warp_panel(d,elapsed)
    elif key in ("dtw_rates","dtw_check","dtw_tempo"):
        warp_counts(d,key)
    elif key=="blind_source":
        heading(d,"Which verse did we hear?","Two independent readings from the Su-śrotā speech corpus")
        for i,(text_,desc,col) in enumerate([
                ("विनश्यति विनश्यति","Kumārila, verse 49   /   text only, recording unverified",SUB),
                ("तत्र तत्र","Bhāgavata Purāṇa 1.10.19   /   natural repetition",A),
                ("विनश्यति","Bhagavad Gītā 4.40   /   one spoken occurrence",A)]):
            y=430+i*157
            line(d,82,y-73,1837,y-73)
            hindi(im,82,y,text_,51,col)
            txt(d,640,y,desc,39,WHITE,SEMI,1190)
    elif key in AFTER:
        blind_panel(im,d,AFTER[key],0)
        d.rectangle((1090,350,1840,478),fill=BG)
        txt(d,1835,433,"LISTEN NEXT",33,SUB,MONO,550,"rm")
    elif key=="blind_method":
        bands(d,"What counts as a possible copy?","Offline CUDA scan   /   16 kHz audio   /   No source labels",[
            ("Compare","160 ms windows, starting every 80 ms",WHITE),
            ("Search","All sample delays from 0.20 to 1.50 seconds",B),
            ("Hold for review","Peak normalized correlation of 0.995 or higher",GOLD)])
    elif key=="blind_results":
        heading(d,"Which recordings triggered review?","11 source clips   /   Original and edited versions share audio   /   Not independent speakers")
        for x,s in [(82,"Recording"),(1050,"Passed"),(1480,"Flagged")]:
            txt(d,x,375,s,34,SUB,SEMI)
        for j,(name,title) in enumerate([("natural_repeat","Natural repeated words"),("single_original","Original with one vinaśyati"),
                         ("exact_retry","Exact copy inserted"),("gain_noise_retry","Copy with gain change and noise"),
                         ("stretch_retry","Copy lengthened by 3%")]):
            y=463+89*j
            v=DATA["counts"][name]
            line(d,82,y-44,1837,y-44)
            c=ALERT if j==4 else WHITE
            txt(d,82,y,title,39,c,SEMI)
            txt(d,1050,y,v["pass"],40,c,MONO)
            txt(d,1480,y,v["review"],40,c,MONO)
    elif key=="blind_words":
        heading(d,"Two pronunciations, joined by editing","Three human recordings   /   Six ordered pairs   /   No paired recitation of verse 49")
        hindi(im,82,435,"विनश्यति",82,A)
        txt(d,755,431,"+",70,WHITE,BOLD)
        hindi(im,1030,435,"विनश्यति",82,GOLD)
        txt(d,82,546,"Recording A",40,A,SEMI)
        txt(d,1030,546,"Recording B",40,GOLD,SEMI)
        line(d,82,649,1837,649)
        txt(d,82,765,"6 of 6 passed the copy check. Intent was not inferred.",48,WHITE,SEMI)
    elif key=="blind_limit":
        heading(d,"Same sound, opposite intentions","Matched inputs   /   No position or delivery information")
        for i,title in enumerate(("Network retry","Deliberate edit")):
            y=440+170*i
            txt(d,82,y,title,40,WHITE,BOLD)
            draw_wave(d,envelope("human_retry")[::2],515,y,864,137,GOLD,1)
            txt(d,1835,y,"REVIEW",33,ALERT,MONO,180,"rm")
        txt(d,82,806,"All 3 intentional copies were flagged too.",46,GOLD,SEMI)
    else:
        bands(d,"A flag is not a verdict","What the listener needs to know",[
            ("Sound","A close match can trigger review.",A),
            ("Origin","The audio alone cannot prove a network retry.",GOLD),
            ("Next","Why a Hindi lamp instruction raised this question",WHITE)])


def frame(k):
    t=k/F
    start,end,key=next(s for s in events if s[0]<=t<s[1])
    name=("01   /   HINDI" if key in ("opening","source","lamp","lamp2","fire") or key in clips else
          "02   /   TRANSFER" if key in ("transfer","port","error","check") else
          "03   /   PLAYBACK" if key in ("notice","clock","later") else "04   /   RESULT")
    context=key in ("gayatri","verse","grammar")
    im=(bg("SANSKRIT   /   AUDIO ONLY","RTX 5070 Ti LAPTOP   /   CUDA") if key in BLIND or key in human else
        bg("01   /   GPU REPLAY","SYNTHETIC   /   RTX 5070 Ti LAPTOP") if key in packet_keys else
        bg("01   /   SANSKRIT","TEXT CONTEXT   /   NOT HINDI AUDIO") if context else
        bg(name,"PRIVATE LISTENING CUT" if private else "ARCHIVAL INPUT   /   ENGLISH NARRATION"))
    d=ImageDraw.Draw(im)
    if key in BLIND or key in human:
        blind_panel(im,d,key,t-start)
    elif key=="opening":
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
    elif key in packet_keys:
        packet_view(im,d,key,t-start,end-start)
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
    draw_caption(d,t,audio,LINES if key in LINES else labels if key in human else sound_labels if key in sounds else clips)
    line(d,0,H-4,int(W*k/frames),H-4,A,8)
    return im


def render():
    export()
    if not private:
        im=bg("SANSKRIT    /    HINDI","RESEARCH FILM")
        d=ImageDraw.Draw(im)
        blind_panel(im,d,"blind_intro",0)
        d.polygon([(87,964),(87,1024),(134,994)],fill=GOLD)
        txt(d,176,990,"Listen to the disputed repeat",44,WHITE,BOLD)
        runtime=round(frames/F)
        txt(d,1828,990,f"{runtime//60}:{runtime%60:02}    /    English captions",36,SUB,SEMI,620,"rm")
        im.resize((1280,720),Image.Resampling.LANCZOS).save(D/"ritual-preview.png")
    if "--preview" in sys.argv:
        for i,(on,off,key) in enumerate(events):
            frame(round((on+off)/2*F)).resize((960,540)).save(WORK/(key+".png"))
        return
    now=time.perf_counter()
    p=subprocess.Popen(["ffmpeg","-y","-v","error","-f","rawvideo","-pix_fmt","rgb24","-s","1920x1080",
        "-r",str(F),"-i","-","-i",str(WORK/(NAME+".wav")),"-c:v","libx264","-threads","5","-preset","veryfast",
        "-crf","17","-pix_fmt","yuv420p","-c:a","aac","-b:a","160k","-movflags","+faststart",
        "-metadata","title=Did the reader say it twice? | Sanskrit and Hindi speech",
        str(D/(NAME+".mp4"))],stdin=subprocess.PIPE)
    try:
        last=None
        for k in range(frames):
            t=k/F
            a,b,name=next(q for q in events if q[0]<=t<q[1])
            # Draw the moving scheduler at full frame rate.
            state=(name,round(t*F) if name in ("clock","notice","later","arrival","dtw_path","embedding_grid",
                                                "fusion_scores",*sounds,*human)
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
