"""PDFInfo v2: local import, evidence extraction and explicit coverage accounting.
Network retrieval is separate and only for authorized data access.
"""
import argparse
from collections import Counter
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess

DRAWS = ("MDS", "QS", "MDD", "QD")
CIRCUITS = {"ATP", "CHALLENGER", "WTA", "WTA125"}
READ = "read"
DRAW_LABELS = {
    "MDS": ("singles main draw", "main draw singles", "main draw - singles"),
    "QS": ("singles qualifying draw", "qualifying singles", "qualifying draw singles"),
    "MDD": ("doubles main draw", "main draw doubles", "main draw - doubles"),
    "QD": ("doubles qualifying draw", "qualifying doubles", "qualifying draw doubles"),
}
REASON = re.compile(r"^(.+?)\s+((?:left|right|back|neck|upper|lower|chest|abdominal|abductor|adductor|shoulder|ankle|knee|wrist|foot|hip|leg|arm|elbow|hand|hamstring|calf|illness|injury|medical|ill|sickness|fever|flu|viral|stomach|dizziness|exhaustion|heat|cramp|fatigue|personal|moved\s+into|withdrew|withdrawn|not\s+specified|no\s+reason)\b.*)$", re.I)
INITIAL = re.compile(r"^[A-Z][A-Za-z]{0,4}\.\s+")
STOP = re.compile(r"^(?:lucky losers?|alternates?|seeded players?|seeded teams?|last direct acceptance|atp supervisor|wta supervisor|released|release date|prize money|ranking points|officials?)\b", re.I)


def key(row):
    return (row["circuit"], int(row["year"]), str(row["tournament_id"]), row["draw"])


def slots(rows):
    seen = set()
    for row in rows:
        circuit = row["circuit"].strip().upper()
        year = int(row["year"])
        tid = row["tournament_id"].strip()
        if circuit not in CIRCUITS or not tid.isdigit() or not 1900 <= year <= 2100:
            raise ValueError("Invalid calendar identity")
        for draw in DRAWS:
            state = (row.get(draw) or "unknown").strip().lower()
            evidence = (row.get(draw+"_evidence") or "").strip()
            if state not in {"yes","no","unknown"}:
                raise ValueError("Invalid draw applicability")
            if state == "no" and not evidence:
                raise ValueError("Non-applicable requires explicit evidence")
            url = (f"https://wtafiles.wtatennis.com/pdf/draws/{year}/{tid}/{draw}.pdf"
                   if circuit.startswith("WTA") else
                   f"https://www.protennislive.com/posting/{year}/{tid}/{draw.lower()}.pdf")
            item = dict(circuit=circuit,year=year,tournament_id=tid,draw=draw,
                        tournament=row.get("slug") or row.get("tournament") or tid,
                        calendar_url=row.get("calendar_url"), applicability=state,
                        applicability_evidence=evidence or None,candidate_url=url)
            if key(item) in seen:
                raise ValueError("Duplicate calendar tournament/draw: "+str(key(item)))
            seen.add(key(item))
            yield item


def file_path(root, item):
    c,y,t,d=key(item)
    return Path(root)/c/str(y)/t/(d+".pdf")


def joined_rows(lines):
    """Preserve text; combine wrapped lines only when an identifiable record precedes them."""
    rows=[]
    for line in lines:
        line=line.strip()
        if not line:
            continue
        if STOP.match(line):
            break
        if INITIAL.match(line) or re.match(r"^.+?\s+\([^)]+\)\s*$",line):
            rows.append(line)
        elif rows and INITIAL.match(rows[-1]) and not re.search(r"\s{2,}",line):
            rows[-1]+=" "+line
        else:
            rows.append(line)
    return rows


def record(evidence, kind, page):
    # Literal published reason, not a medical diagnosis; doubles may identify a pair.
    name=reason=None
    paren=re.fullmatch(r"(.+?)\s*\(([^()]*)\)",evidence)
    m=REASON.match(evidence)
    if paren:
        name,reason=paren.groups()
    elif m and INITIAL.match(m.group(1)):
        name,reason=m.groups()
    return dict(incident_type=kind,raw_player_name=name.strip() if name else None,
                published_reason=reason.strip() if reason else None,
                player_source_id=None,event_date=None,page=page,evidence=evidence,
                review_status="needs_identity_review" if name and reason else "needs_row_review")


def parse_layout(text, draw, year):
    pages=[page for page in text.split("\f") if page.strip()]
    if not pages:
        return {"status":"unreadable","reason":"no extractable text","incidents":[]}
    heading=" ".join(" ".join(pages[0].splitlines()[:16]).lower().split())
    if not any(label in heading for label in DRAW_LABELS[draw]):
        # ATP sometimes puts the discipline and draw label on separate lines.
        discipline="singles" if draw in ("MDS","QS") else "doubles"
        phase="qualifying" if draw in ("QS","QD") else "main draw"
        if not (discipline in heading and phase in heading and "draw" in heading):
            return {"status":"layout_review","reason":"draw heading not verified","incidents":[]}
    if not re.search(r"\b"+str(year)+r"\b",heading):
        return {"status":"layout_review","reason":"season heading not verified","incidents":[]}
    incidents=[]
    recognized=[]
    for page_no,page in enumerate(pages,1):
        lines=page.splitlines()
        for i,line in enumerate(lines):
            withdrawal=re.search(r"\bWithdrawals\b",line,re.I)
            retire=re.search(r"\bRetirements(?:\s*/\s*W\.?O\.?)?\b",line,re.I)
            if not withdrawal or not retire or withdrawal.start()>=retire.start():
                continue
            # Column boundaries are derived from the PDF's own section headers.
            start,split=withdrawal.start(),retire.start()
            next_header=re.search(r"\b(?:ATP Supervisor|WTA Supervisor|Released|Prize Money|Last Direct Acceptance)\b",line[retire.end():],re.I)
            right=retire.end()+next_header.start() if next_header else None
            following=lines[i+1:]
            left_lines=[x[start:split].strip() for x in following]
            right_lines=[x[split:right].strip() for x in following]
            for content,kind in [(left_lines,"withdrawal"),(right_lines,"retirement_or_walkover")]:
                for raw in joined_rows(content):
                    incidents.append(record(raw,kind,page_no))
            recognized.append(page_no)
            break
    if not recognized:
        return {"status":"layout_review","reason":"incident columns not found","incidents":[]}
    return {"status":READ if len(recognized)==len(pages) else "layout_review",
            "reason":None if len(recognized)==len(pages) else "one or more pages lack verified incident columns",
            "pages":len(pages),"incident_pages":recognized,
            "incident_count":len(incidents),"incidents":incidents,
            "note":"Candidate rows from published sections; identity and ambiguous layout need review."}


def read_pdf(path,item,archive):
    try:
        data=path.read_bytes()
        if len(data)>30_000_000 or not data.startswith(b"%PDF-"):
            return {"status":"invalid_pdf","reason":"not bounded PDF","incidents":[]}
        digest=hashlib.sha256(data).hexdigest()
        archive=Path(archive); archive.mkdir(parents=True,exist_ok=True)
        dst=archive/(digest+".pdf")
        if not dst.exists():
            shutil.copyfile(path,dst)
        process=subprocess.run(["pdftotext","-layout",str(path),"-"],capture_output=True,timeout=45,check=True)
        parsed=parse_layout(process.stdout.decode("utf-8","replace"),item["draw"],item["year"])
        parsed.update(sha256=digest,bytes=len(data),imported_at=datetime.now(timezone.utc).isoformat())
        for row in parsed["incidents"]:
            row.update(circuit=item["circuit"],season=item["year"],tournament_id=item["tournament_id"],
                       draw=item["draw"],pdf_url=item["candidate_url"],pdf_sha256=digest)
        return parsed
    except (OSError,ValueError,subprocess.SubprocessError) as error:
        return {"status":"read_error","reason":str(error),"incidents":[]}


def audit(calendar,expectations,root,archive,observations=()):
    states={key(x):x for x in observations}
    all_slots=list(slots(calendar))
    docs=[]
    for item in all_slots:
        observed=states.get(key(item),{})
        path=file_path(root,item)
        result=dict(item,http_status=observed.get("http_status"),retrieved_at=observed.get("retrieved_at"),retrieved_on=observed.get("retrieved_on"))
        if path.is_file():
            result.update(read_pdf(path,item,archive))
            result["source_verified"] = bool(observed.get("http_status")==200 and observed.get("source_url")==item["candidate_url"] and observed.get("sha256") and observed["sha256"]==result.get("sha256"))
        elif item["applicability"]=="no":
            result.update(status="not_applicable",incidents=[])
        elif observed.get("http_status")==404:
            result.update(status="missing_404",incidents=[])
        elif observed.get("http_status") in (403,429):
            result.update(status="access_blocked",incidents=[])
        elif observed:
            result.update(status="retrieval_error",incidents=[])
        else:
            result.update(status="pending",incidents=[])
        docs.append(result)
    groups={(d["circuit"],d["year"]) for d in docs}
    refs={(x["circuit"],int(x["year"])):x for x in expectations}
    summary=[]
    for c,y in sorted(groups|refs.keys()):
        subset=[d for d in docs if (d["circuit"],d["year"])==(c,y)]
        ids={d["tournament_id"] for d in subset}
        ref=refs.get((c,y),{})
        expected=ref.get("expected")
        matched=ref.get("basis")=="completed_calendar" and expected is not None and len(ids)==expected
        read_ids={d["tournament_id"] for d in subset if d["status"]==READ}
        complete={t for t in ids if all(d["status"]=="not_applicable" or (d["status"]==READ and d.get("source_verified")) for d in subset if d["tournament_id"]==t)}
        summary.append(dict(circuit=c,year=y,reference_expected=expected,reference_basis=ref.get("basis"),
                            calendar_tournaments=len(ids),calendar_reconciled=matched,
                            tournaments_with_pdf_read=len(read_ids),tournaments_all_draws_resolved=len(complete),
                            candidate_draw_slots=len(subset),status_counts=dict(Counter(d["status"] for d in subset)),
                            by_draw={draw:dict(Counter(d["status"] for d in subset if d["draw"]==draw)) for draw in DRAWS},
                            candidate_incidents=sum(len(d["incidents"]) for d in subset),
                            season_documents_complete=bool(matched and ids and len(ids)==len(complete))))
    return {"summary":summary,"documents":docs}


def main():
    p=argparse.ArgumentParser(description="Audit authorized local ATP/Challenger/WTA PDFs; no network")
    p.add_argument("--calendar",required=True)
    p.add_argument("--expectations",required=True)
    p.add_argument("--input",required=True)
    p.add_argument("--archive",required=True)
    p.add_argument("--observations")
    p.add_argument("--output",required=True)
    a=p.parse_args()
    with open(a.calendar,encoding="utf-8-sig",newline="") as f: calendar=list(csv.DictReader(f))
    expectations=json.loads(Path(a.expectations).read_text(encoding="utf-8"))
    observations=json.loads(Path(a.observations).read_text(encoding="utf-8")) if a.observations else []
    result=audit(calendar,expectations,a.input,a.archive,observations)
    Path(a.output).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf-8")
    print(json.dumps(result["summary"],ensure_ascii=False,indent=2))


if __name__=="__main__":
    main()
