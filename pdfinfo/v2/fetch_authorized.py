"""Optional authorized retrieval of official draw URLs. Do not run without permission."""
import argparse
from datetime import datetime, timezone
import csv
import hashlib
import json
from pathlib import Path
import time
from urllib.request import build_opener, HTTPRedirectHandler
from urllib.parse import urlparse
from urllib.error import HTTPError, URLError
from import_draws import slots, file_path, key

ALLOWED={"wtafiles.wtatennis.com","www.protennislive.com"}
MAX_BYTES=30_000_000


class OfficialRedirect(HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        parsed=urlparse(newurl)
        if parsed.scheme!="https" or parsed.hostname not in ALLOWED:
            raise HTTPError(newurl,403,"redirect outside official host",headers,fp)
        return super().redirect_request(req,fp,code,msg,headers,newurl)


def main():
    p=argparse.ArgumentParser(description="Authorized draw retrieval only")
    p.add_argument("--calendar",required=True)
    p.add_argument("--input",required=True)
    p.add_argument("--observations",required=True)
    p.add_argument("--written-permission-reference",required=True,help="Reference to permission from the relevant data owner")
    p.add_argument("--limit",required=True,type=int,help="Maximum requests authorized for this run")
    p.add_argument("--delay",type=float,default=3.0)
    a=p.parse_args()
    if not a.written_permission_reference.strip() or not 1<=a.limit<=100 or a.delay<1:
        p.error("Supply written permission reference, limit 1–100 and delay at least one second")
    with open(a.calendar,encoding="utf-8-sig",newline="") as f: candidates=list(slots(csv.DictReader(f)))
    dst=Path(a.observations)
    previous=json.loads(dst.read_text()) if dst.exists() else []
    observations={key(x):x for x in previous}
    opener=build_opener(OfficialRedirect)
    count=0
    blocked=set()
    for item in candidates:
        if count>=a.limit: break
        path=file_path(a.input,item)
        url=item["candidate_url"]
        host=urlparse(url).hostname
        if host in blocked or path.exists() or item["applicability"]=="no": continue
        row={k:item[k] for k in ("circuit","year","tournament_id","draw")}
        row.update(source_url=url,retrieved_at=datetime.now(timezone.utc).isoformat())
        count+=1
        try:
            with opener.open(url,timeout=25) as response:
                row["http_status"]=response.status
                data=response.read(MAX_BYTES+1)
            if len(data)>MAX_BYTES or not data.startswith(b"%PDF-"):
                row["error"]="not a bounded PDF"
            else:
                path.parent.mkdir(parents=True,exist_ok=True)
                temp=path.with_suffix(".part")
                temp.write_bytes(data)
                temp.replace(path)
                row["sha256"]=hashlib.sha256(data).hexdigest()
        except HTTPError as error:
            row["http_status"]=error.code
            if error.code in (403,429):
                blocked.add(host)
        except (URLError,TimeoutError,OSError) as error:
            row["error"]=str(error)
        observations[key(item)]=row
        dst.parent.mkdir(parents=True,exist_ok=True)
        tmp=dst.with_suffix(".part")
        tmp.write_text(json.dumps(list(observations.values()),indent=2),encoding="utf-8")
        tmp.replace(dst)
        print(json.dumps(row),flush=True)
        time.sleep(a.delay)


if __name__=="__main__":
    main()
