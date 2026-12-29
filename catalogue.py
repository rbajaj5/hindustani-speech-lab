"""Index public record links only; never retrieve media or personal data."""
import argparse
import json
import time
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin
from urllib.request import Request, urlopen

SITE="https://boli.unreal-tece.co.in"
COLLECTIONS={"hyderabad":"boli-dakhini-translation","awadhi":"boli-awadhi-translation",
             "braj":"boli-braj-bhasha-translation-1"}


class Records(HTMLParser):
    def __init__(self):
        super().__init__()
        self.url=None
        self.links=[]
        self.more=None

    def handle_starttag(self,tag,attrs):
        if tag!="a":
            return
        self.url=dict(attrs).get("href","")

    def handle_data(self,data):
        if not self.url:
            return
        if data.strip()=="Audio" and self.url.startswith("/showcase/collections/project-boli/entities/"):
            self.links.append(urljoin(SITE,self.url))
        if "More audio recordings" in data and self.url.startswith("/showcase/boli-"):
            self.more=urljoin(SITE,self.url.split("#")[0])

    def handle_endtag(self,tag):
        if tag=="a":
            self.url=None


def collect(name):
    url=SITE+"/showcase/"+COLLECTIONS[name]
    seen=set()
    records=[]
    while url and url not in seen and len(seen)<12:
        seen.add(url)
        with urlopen(Request(url,headers={"User-Agent":"HindustaniSpeechLab/1.0 public index"}),timeout=35) as page:
            parser=Records()
            parser.feed(page.read().decode("utf8"))
        if not parser.links:
            raise ValueError("No public audio links: "+url)
        records.extend(parser.links)
        print(name,len(seen),len(set(records)),flush=True)
        url=parser.more
        time.sleep(.6)
    if url or len(records)!=len(set(records)):
        raise ValueError("Review pagination before updating the catalogue")
    return records


if __name__=="__main__":
    ap=argparse.ArgumentParser()
    ap.add_argument("collection",choices=COLLECTIONS)
    args=ap.parse_args()
    records=collect(args.collection)
    folder=Path("sources")
    folder.mkdir(exist_ok=True)
    (folder/(args.collection+".json")).write_text(json.dumps(records,indent=2)+"\n",encoding="utf8")
