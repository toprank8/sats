"""Reconcile SATS calendar identity with a private archive.
No network, no raw files committed, no assumptions about missing draw slots.
"""
import argparse, csv, json
from collections import defaultdict, Counter
from pathlib import Path

def category(x):
    return {"Championships":"Finals"}.get(x,x)
def numeric(x):
    return isinstance(x,str) and x.isdigit() and int(x)>0

def inventory(archive,year):
    cards=[];manual=[]
    for src,rows in archive.items():
        if src not in ("tours_atp","tours_wta"):continue
        side="ATP" if src=="tours_atp" else "WTA"
        for r in rows:
            if len(r)!=22:raise ValueError("unexpected archive layout")
            if not r[3].startswith(str(year)+"-"):continue
            label=r[17];form=None;external=None;proof="candidate"
            if side=="WTA" and (label.startswith("WTA ") or label in ("Grand Slam","Championships")):
                circuit="WTA125" if label=="WTA 125" else "WTA"
                external=r[12];field="SITE_T"
            elif side=="ATP" and (label.startswith("ATP ") or label in ("Grand Slam","Finals","United Cup","Laver Cup")):
                circuit="ATP";external=r[12];field="SITE_T"
            elif side=="ATP" and label.startswith("Challenger "):
                circuit="CHALLENGER";external=r[12];field="SITE_T"
            elif label in ("Future","ITF Event"):
                circuit="ITF_M" if side=="ATP" else "ITF_W"
                external=r[19];field="RESERVE_CHAR_T"
            else:
                manual.append({"source":src,"archive_id":r[0],"name":r[1],"reason":"special_or_unscoped_competition","category":label})
                continue
            cards.append({"source":src,"archive_id":r[0],"year":year,"circuit":circuit,
                "category":category(label),"name":r[1],"edition_date":r[3][:10],"candidate_id":external if numeric(external) else None,
                "candidate_field":field,"identity_status":"candidate" if numeric(external) else "missing_candidate",
                "draws":{q:"unknown" for q in ("MDS","QS","MDD","QD")}})
    # A same-year ID may be ambiguous across circuit levels of its provider.
    buckets=defaultdict(list)
    for a in cards:
        domain="ATP" if a["circuit"] in ("ATP","CHALLENGER") else "WTA" if a["circuit"] in ("WTA","WTA125") else a["circuit"]
        if a["candidate_id"]:buckets[(domain,year,a["candidate_id"])].append(a)
    for entries in buckets.values():
        if len(entries)>1:
            for a in entries:a["identity_status"]="candidate_conflict"
    return cards,manual

def reconcile(cards,calendar,year):
    official=defaultdict(list); archive=defaultdict(list)
    for a in cards:
        if a["circuit"] in ("ATP","CHALLENGER","WTA","WTA125") and a["candidate_id"]:
            archive[(a["circuit"],a["year"],a["candidate_id"])].append(a)
    for r in calendar:
        if str(r["year"])!=str(year):continue
        # The PDFInfo calendar uses WTA125 rather than WTA 125 internally.
        circuit=r["circuit"].strip().upper().replace("WTA 125","WTA125")
        key=(circuit,year,r["tournament_id"].strip())
        official[key].append(r)
    unmatched=[];conflicts=[];verified=[]
    for key,rows in official.items():
        found=archive.get(key,[])
        if len(rows)!=1 or len(found)>1:
            conflicts.append({"key":key,"reason":"duplicate_or_ambiguous_ID"});continue
        if not found:unmatched.append({"key":key,"reason":"not_in_archive"});continue
        a=found[0];r=rows[0]
        if a["identity_status"]!="candidate" or category(r["category"])!=a["category"]:
            conflicts.append({"key":key,"reason":"category_or_identity_conflict","archive":a["category"],"calendar":r["category"]});continue
        if not r.get("calendar_url") or not r.get("calendar_status"):
            conflicts.append({"key":key,"reason":"missing_evidence"});continue
        a["identity_status"]="calendar_id_matched"
        a["calendar_evidence"]=r["calendar_url"];a["calendar_status"]=r["calendar_status"];a["slug"]=r.get("slug")
        # No draw existence or publication inferred from calendar match.
        verified.append({"circuit":key[0],"year":year,"external_id":key[2],"archive_id":a["archive_id"],"evidence":r["calendar_url"]})
    return {"links":verified,"unmatched_calendar":unmatched,"conflicts":conflicts}

def run(archive, calendar, year):
    cards,manual=inventory(archive,year); result=reconcile(cards,calendar,year)
    counts=Counter((a["circuit"],a["identity_status"]) for a in cards)
    result["summary"]={f"{c}:{s}":n for (c,s),n in sorted(counts.items())}
    result["inventory"]=cards;result["manual"]=manual
    return result

def candidate_calendar(report):
    """ATP/CH candidate slots only. These rows cannot establish official coverage."""
    for a in report["inventory"]:
        if a["circuit"] not in ("ATP","CHALLENGER") or a["identity_status"]!="candidate":continue
        yield {"circuit":a["circuit"],"year":a["year"],"tournament_id":a["candidate_id"],
               "slug":a["name"],"category":a["category"],"calendar_status":"candidate_unverified",
               "calendar_url":"","MDS":"unknown","QS":"unknown","MDD":"unknown","QD":"unknown"}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--archive-json",required=True);p.add_argument("--calendar",required=True)
    p.add_argument("--year",required=True,type=int);p.add_argument("--output",required=True);p.add_argument("--candidate-calendar")
    a=p.parse_args()
    with open(a.calendar,encoding="utf-8-sig",newline="") as f:calendar=list(csv.DictReader(f))
    report=run(json.loads(Path(a.archive_json).read_text()),calendar,a.year)
    dest=Path(a.output);dest.parent.mkdir(parents=True,exist_ok=True)
    if dest.exists():raise FileExistsError("choose a new private report path")
    import os
    fd=os.open(dest,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"w") as f:json.dump(report,f,ensure_ascii=False,indent=2)
    if a.candidate_calendar:
        rows=list(candidate_calendar(report))
        fields=["circuit","year","tournament_id","slug","category","calendar_status","calendar_url","MDS","QS","MDD","QD"]
        fd=os.open(a.candidate_calendar,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,"w",newline="",encoding="utf-8") as f:
            writer=csv.DictWriter(f,fieldnames=fields);writer.writeheader();writer.writerows(rows)
    print(json.dumps({"summary":report["summary"],"matched":len(report["links"]),"unmatched":len(report["unmatched_calendar"]),"conflicts":len(report["conflicts"])},ensure_ascii=False))

if __name__=="__main__":main()
