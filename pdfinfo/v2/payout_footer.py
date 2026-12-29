"""Read the edition's published ranking/price footer from verified PDFs.
No network. Only exact and internally consistent stage-value pairs are emitted.
"""
import argparse,hashlib,json,re,subprocess
from decimal import Decimal
from pathlib import Path
from collections import Counter

STAGE=re.compile(r"\b(?:Round\s+of\s+(?:128|64|32|16)|Quarterfinals|Semifinals|Final|Winner|Qualifier|Q[123])\b",re.I)
CELL=re.compile(r'(?P<symbol>US\$|A\$|C\$|€|£|\$|CHF|USD|EUR|GBP|AUD|CAD)\s*(?P<amount>(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,2})?)\s*(?P<points>\d+)\s*pts?\b',re.I)
CURRENCIES={"€":"EUR","£":"GBP","US$":"USD","A$":"AUD","C$":"CAD","CHF":"CHF","USD":"USD","EUR":"EUR","GBP":"GBP","AUD":"AUD","CAD":"CAD"}
DRAW_HEADING={"MDS":"singles main draw","MDD":"doubles main draw","QS":"singles qualifying draw","QD":"doubles qualifying draw"}
STAGE_CODES={"quarterfinals":"QF","semifinals":"SF","final":"F","winner":"W","qualifier":"Q_PASS"}
def stage_code(text):
    s=" ".join(text.lower().split())
    return "R"+s.rsplit(" ",1)[-1] if s.startswith("round of ") else STAGE_CODES.get(s,s.upper())

def parse_footer(text,draw,season):
    if draw not in DRAW_HEADING:return {"status":"invalid_draw","rows":[]}
    pages=[p for p in text.split("\f") if p.strip()]
    if not pages:return {"status":"no_text","rows":[]}
    heading=" ".join(" ".join(pages[0].splitlines()[:16]).lower().split())
    if DRAW_HEADING[draw] not in heading or not re.search(r"\b"+str(season)+r"\b",heading):
        return {"status":"heading_unverified","rows":[]}
    blocks=[]
    for page_no,page in enumerate(pages,1):
        lines=page.splitlines()
        for i,line in enumerate(lines):
            labels=STAGE.findall(line)
            if len(labels)<2 or STAGE.sub("",line).strip():continue
            stages=[stage_code(x) for x in labels]
            if len(set(stages))!=len(stages):continue
            isqual=draw in ("QS","QD")
            if isqual and any(x not in ("Q1","Q2","Q3","Q_PASS") for x in stages):continue
            if not isqual and any(x.startswith("Q") and x!="QF" for x in stages):continue
            next_line=next((x for x in lines[i+1:i+4] if x.strip()),"")
            cells=list(CELL.finditer(next_line))
            if len(cells)!=len(stages) or CELL.sub("",next_line).strip():continue
            rows=[]
            for stage,m in zip(stages,cells):
                symbol=m["symbol"].upper(); amount=Decimal(m["amount"].replace(",",""));pts=int(m["points"])
                if amount<0 or pts<0:break
                rows.append({"stage":stage,"published_points":pts,"amount":format(amount,"f"),"currency":CURRENCIES.get(symbol),"raw_currency":m["symbol"],
                    "form":"singles" if draw in ("MDS","QS") else "doubles","phase":"qualifying" if isqual else "main",
                    "prize_scope":"singles_draw" if draw in ("MDS","QS") else "doubles_draw_unit_unverified",
                    "page":page_no,"literal_evidence":next_line.strip()})
            if len(rows)==len(stages):blocks.append(rows)
    if not blocks:return {"status":"footer_not_recognized","rows":[]}
    def signature(rows):return tuple((r["stage"],r["published_points"],r["amount"],r["currency"],r["raw_currency"]) for r in rows)
    if len({signature(x) for x in blocks})!=1:return {"status":"footer_conflict","rows":[]}
    return {"status":"read","rows":blocks[0],"observed_pages":[x[0]["page"] for x in blocks]}

def run(audit,identity,archive):
    linkmap={(x["circuit"],x["year"],str(x["external_id"])):x for x in identity["links"]}
    outputs=[];counts=Counter()
    for doc in audit["documents"]:
        if doc.get("status")!="read" or doc.get("source_verified") is not True:continue
        sha=doc.get("sha256","")
        if not re.fullmatch(r"[a-f0-9]{64}",sha):continue
        key=(doc["circuit"],doc["year"],str(doc["tournament_id"]))
        link=linkmap.get(key)
        if not link:counts["identity_unverified"]+=1;continue
        path=Path(archive)/(sha+".pdf")
        if not path.is_file() or path.stat().st_size>30_000_000 or hashlib.sha256(path.read_bytes()).hexdigest()!=sha:
            counts["file_unverified"]+=1;continue
        try:
            t=subprocess.run(["pdftotext","-layout",str(path),"-"],capture_output=True,timeout=45,check=True)
            result=parse_footer(t.stdout.decode("utf-8","replace"),doc["draw"],doc["year"])
        except (OSError,ValueError,subprocess.SubprocessError):result={"status":"read_error","rows":[]}
        counts[result["status"]]+=1
        counts["round_rows"]+=len(result["rows"])
        outputs.append({"archive_tournament_id":link["archive_id"],"circuit":key[0],"season":key[1],
                        "external_tournament_id":key[2],"draw":doc["draw"],"pdf_sha256":sha,"pdf_url":doc["candidate_url"],**result})
    return {"summary":dict(counts),"documents":outputs}

if __name__=="__main__":
    p=argparse.ArgumentParser()
    for field in ("audit","identity","archive","output"):p.add_argument("--"+field,required=True)
    a=p.parse_args();out=run(json.loads(Path(a.audit).read_text()),json.loads(Path(a.identity).read_text()),a.archive)
    import os
    fd=os.open(a.output,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"w") as f:json.dump(out,f,ensure_ascii=False,indent=2)
    print(out["summary"])
