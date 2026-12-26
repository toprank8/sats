"""Hourly-safe local PDFInfo scan. No network requests or access-control workarounds."""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import tempfile
from import_draws import audit, slots, file_path, CIRCUITS


def sha(path):
    if not path.is_file():
        return None
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):
            h.update(chunk)
    return h.hexdigest()


def atomic_json(path, data):
    path=Path(path); path.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w",encoding="utf-8",dir=path.parent,delete=False) as t:
        temp=Path(t.name)
        json.dump(data,t,ensure_ascii=False,indent=2)
    temp.replace(path)


def run(calendar_path,expectations_path,root,archive,observations_path,output,state_path,circuits):
    calendar_path=Path(calendar_path); expectations_path=Path(expectations_path)
    root=Path(root); output=Path(output); state_path=Path(state_path)
    observations_path=Path(observations_path) if observations_path else None
    with calendar_path.open(encoding="utf-8-sig",newline="") as f:
        calendar=[r for r in csv.DictReader(f) if r["circuit"].strip().upper() in circuits]
    expectations=[r for r in json.loads(expectations_path.read_text()) if r["circuit"] in circuits]
    if not calendar:
        return {"result":"calendar_missing","circuits":sorted(circuits)}
    candidates=list(slots(calendar))
    fingerprint={str(file_path(root,i)):sha(file_path(root,i)) for i in candidates}
    context={"calendar":sha(calendar_path),"expectations":sha(expectations_path),
             "observations":sha(observations_path) if observations_path else None,
             "importer":sha(Path(__file__).with_name("import_draws.py")),
             "scanner":sha(Path(__file__)),
             "circuits":sorted(circuits),"documents":fingerprint}
    previous=json.loads(state_path.read_text()) if state_path.is_file() else {}
    if previous.get("context")==context and output.is_file() and previous.get("output_sha")==sha(output):
        return {"result":"unchanged","documents_present":sum(v is not None for v in fingerprint.values())}
    observations=json.loads(observations_path.read_text()) if observations_path and observations_path.is_file() else []
    report=audit(calendar,expectations,root,archive,observations)
    # A failed parse might be transient: do not skip a future run.
    retry_needed=any(d["status"]=="read_error" for d in report["documents"])
    atomic_json(output,report)
    if not retry_needed:
        atomic_json(state_path,{"context":context,"output_sha":sha(output),
                               "checked_at":datetime.now(timezone.utc).isoformat()})
    return {"result":"audited","summary":report["summary"],"retry_needed":retry_needed}


def main():
    p=argparse.ArgumentParser(description="Run local PDFInfo check once (schedule externally every hour)")
    for name in ("calendar","expectations","input","archive","output","state"):
        p.add_argument("--"+name,required=True)
    p.add_argument("--observations")
    p.add_argument("--circuit",choices=sorted(CIRCUITS),action="append")
    a=p.parse_args()
    print(json.dumps(run(a.calendar,a.expectations,a.input,a.archive,a.observations,
                         a.output,a.state,set(a.circuit or CIRCUITS)),ensure_ascii=False))


if __name__=="__main__":
    main()
