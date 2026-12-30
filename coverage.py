"""Build a per-area scope register and indexes, not a dialect taxonomy."""
from pathlib import Path
import csv
import json
from catalogue import COLLECTIONS,SITE
from countries import UN

LEADS={
 "IN": ("Hindi, Urdu, Dakhini; Hindi ritual speech","https://newsonair.gov.in/regional-units/hyderabad/"),
 "PK": ("Urdu; seek region-specific follow-up","https://catalog.elra.info/en-us/repository/browse/ELRA-S0403/"),
 "BD": ("Local Urdu; community partnership first","https://www.researchgate.net/publication/394394000_To_speak_or_not_to_speak_Urdu_A_Bihari_dilemma_in_Bangladesh"),
 "NP": ("Urdu and Hindi; check local self-labels","https://censusnepal.cbs.gov.np/results/files/result-folder/Language%20in%20Nepal.pdf"),
 "FJ": ("Fiji Hindi; separate comparison","https://www.usp.ac.fj/wp-content/uploads/2022/03/The-Conch-February.pdf"),
 "GY": ("Guyanese Hindustani; separate comparison","https://caribbeanhindustani.org/language/"),
 "TT": ("Trinidadian Hindustani; separate comparison","https://caribbeanhindustani.org/language/"),
 "SR": ("Sarnami; separate comparison","https://caribbeanhindustani.org/language/"),
 "NL": ("Sarnami; separate comparison","https://www.omroepflevoland.nl/gemist/radio/472942/hoe-drie-jonge-hindostaanse-vrouwen-de-sarnami-taal-levend-willen-houden"),
 "MU": ("Mauritian Bhojpuri; related, not pooled","https://govmu.org/EN/newsgov/SitePages/PM-Jugnauth-opens-Bhojpuri-Mahotsav-2024-which-celebrates-Bhojpuri-culture,-heritage-and-arts.aspx"),
 "ZA": ("Hindi broadcasting","https://hindvani.co.za/about/"),
 "AE": ("Hindi-language radio; check language per item","https://www.mirchi.ae/about-us"),
 "NZ": ("Radio Tarana; check language per item","https://becnz.co.nz/media/radio-tarana/"),
 "AU": ("Urdu podcast","https://www.sbs.com.au/language/urdu/en/podcast/gday-australia-in-urdu"),
 "CA": ("Namaste Canada; confirm languages","https://www.omnitv.ca/video/namaste-canada/"),
 "GB": ("Urdu broadcasting; check programme origin","https://www.bbc.com/urdu"),
 "US": ("Urdu broadcasting; check programme origin","https://www.voaurdu.com/"),
}


def write():
    src=Path("sources")
    with (src/"areas.csv").open(encoding="utf8") as f:
        areas=list(csv.DictReader(f))
    assert set(LEADS)<={a["iso2"] for a in areas}
    tested={}
    for row in json.loads(Path("audio/manifest.json").read_text(encoding="utf8"))["items"]:
        iso=row["language"].split("_")[1].upper()
        tested[iso]=tested.get(iso,0)+1
    for clip in json.loads(Path("urdu/manifest.json").read_text(encoding="utf8"))["items"]:
        assert clip["city"] in {"Hyderabad", "Lucknow"}
        tested["IN"] += 1
    with (src/"coverage.csv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(["iso2","country_or_area","included_speech_clips","scope","target_or_lead","context_url"])
        for a in areas:
            key=a["iso2"]
            n=tested.get(key,0)
            w.writerow([key,a["country_or_area"],n,"pilot" if n else
                        "lead only" if key in LEADS else "not surveyed",*LEADS.get(key,("",""))])
    out=["# Listening directory","",
         "[Hyderabad and Lucknow listening study](../urdu/README.md): eight Urdu clips from two "
         "talks in India. The counts below also include four Hindi and four Urdu FLEURS clips. "
         "These archival talks are distinct from the bulletin links below.","",
         f"The [coverage register](coverage.csv) starts from [UN M49]({UN}) countries and areas. "
         "It is a research checklist, not a distribution map. Zero is not evidence of absence. "
         "A broadcast location is not a speaker's birthplace, accent, caste or nationality.","",
         "[Judeo-Urdu in Hebrew script](../urdu/judeo_urdu/README.md) is a separate text collection. "
         "Its entries do not count toward recorded speech coverage.","",
         "## Indian Urdu and Hindi","",
         "Links to Akashvani audio bulletins, indexed by the broadcaster's city and language. "
         "Audio is not copied or scored. Broadcast Urdu is not automatically Dakhini or Lucknowi colloquial speech.",
         "","| Outlet | Language | Published as listed |","|---|---|---|"]
    for r in json.loads((src/"bulletins.json").read_text(encoding="utf8")):
        out.append(f'| {r["city"]} | {r["language"]} | [{r["published"]}]({r["link"]}) |')
    out+=["","## Community collections","",
          "These are links to Project BoLI / UnReaL-TecE public records. "
          "Use each project's own audio browser and observe contributor, community and licensing terms. "
          "No media, contributor profiles or transcripts from these collections are redistributed or used for inference. "
          "Awadhi and Braj are comparison collections, not presumed regional Urdu.",""]
    for key,name in COLLECTIONS.items():
        records=json.loads((src/(key+".json")).read_text(encoding="utf8"))
        label={"hyderabad":"Dakhini, Hyderabad","awadhi":"Awadhi","braj":"Braj Bhasha"}[key]
        out+=["### "+label,"",f"[Source and terms]({SITE}/showcase/{name}) · [Audio browser]({SITE}/showcase/{name}/audio-browse)",""]
        for i in range(0,len(records),10):
            out+=[" · ".join(f"[{j+1:03}]({url})" for j,url in enumerate(records[i:i+10],i)),""]
    out+=["## Further leads","",
          "Context, archives and possible partners only. No speech consent or dataset license implied.",""]
    for a in areas:
        if a["iso2"] in LEADS:
            desc,url=LEADS[a["iso2"]]
            out.append(f'- [{a["country_or_area"]}]({url}): {desc}.')
    (src/"README.md").write_text("\n".join(out)+"\n",encoding="utf8")


if __name__=="__main__":
    write()
