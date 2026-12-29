"""Read broadcaster-published links only. No audio, PDF or social site downloads."""
from html.parser import HTMLParser
from urllib.parse import urlparse, parse_qs
from urllib.request import urlopen
from pathlib import Path
import json

SITE="https://newsonair.gov.in"
FEEDS=[("Hyderabad","Urdu"),("Lucknow","Urdu"),("Lucknow","Hindi")]


class Index(HTMLParser):
    def __init__(self,city,lang):
        super().__init__()
        self.city,self.lang=city,lang
        self.records={}

    def handle_starttag(self,tag,attrs):
        if tag!="a":
            return
        href=dict(attrs).get("href") or ""
        params=parse_qs(urlparse(href).query)
        # Use the url/text pair; some HTML parsers decode the unescaped
        # separator in the other share link as an HTML quote entity.
        url=params.get("url",[""])[0]
        if not url.startswith(SITE+"/share-bulletin/?id="):
            return
        description=params.get("text",[""])[0]
        fields=dict(item.split(": ",1) for item in description.split(" | ") if ": " in item)
        if (fields.get("City"),fields.get("Language"))!=(self.city,self.lang):
            return
        if not fields.get("Audio","").startswith(SITE+"/wp-content/"):
            return
        self.records[url]=dict(city=self.city,language=self.lang,
                               published=fields["Date"],link=url)


if __name__=="__main__":
    records=[]
    for city,lang in FEEDS:
        url=f"{SITE}/regional-audio/?bulletins_city={city.lower()}&bulletins_lang={lang.lower()}"
        parser=Index(city,lang)
        with urlopen(url,timeout=30) as r:
            parser.feed(r.read().decode("utf8"))
        rows=list(parser.records.values())
        print(city,lang,len(rows),flush=True)
        if not rows:
            raise ValueError("No labelled audio. Review the listing.")
        records.extend(rows)
    Path("sources").mkdir(exist_ok=True)
    Path("sources/bulletins.json").write_text(json.dumps(records,indent=2)+"\n",encoding="utf8")
