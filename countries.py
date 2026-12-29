"""Generate geographic inventory, not a census of Hindustani speakers."""
import csv
from html.parser import HTMLParser
from pathlib import Path
from urllib.request import urlopen

UN="https://unstats.un.org/unsd/methodology/m49/overview/"
class Areas(HTMLParser):
    def __init__(self):
        super().__init__()
        self.table=self.cell=False
        self.rows=[]
        self.row=[]

    def handle_starttag(self,tag,attrs):
        if tag=="table":
            self.table=dict(attrs).get("id")=="downloadTableEN"
        if self.table and tag=="tr":
            self.row=[]
        if self.table and tag=="td":
            self.cell=True
            self.row.append("")

    def handle_data(self,text):
        if self.cell:
            self.row[-1]+=text

    def handle_endtag(self,tag):
        if tag=="td":
            self.cell=False
        if self.table and tag=="tr" and len(self.row)>=12:
            self.rows.append([self.row[i].strip() for i in [10,11,8]])
        if tag=="table":
            self.table=False


if __name__=="__main__":
    with urlopen(UN,timeout=25) as f:
        p=Areas()
        p.feed(f.read().decode("utf8"))
    assert len(p.rows)>230 and len({a for a,b,c in p.rows})==len(p.rows)
    with Path("sources/areas.csv").open("w",encoding="utf8",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow(["iso2","iso3","country_or_area"])
        w.writerows(sorted(p.rows))
    print(len(p.rows))
