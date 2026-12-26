# PDFInfo v2 — ATP, Challenger, WTA and WTA 125

One import pipeline for men's and women's official draws. The original Java code remains unchanged.

## Current implementation

- Four distinct draw slots for every official tournament ID and season: MDS (main singles), QS (qualifying singles), MDD (main doubles), QD (qualifying doubles). Do not assume QD exists for every event. Team events, Slams and unusual formats need explicit review, never automatic deletion from the calendar.
- ATP/Challenger candidate URLs: https://www.protennislive.com/posting/{year}/{id}/{mds|qs|mdd|qd}.pdf
- WTA/WTA 125 candidate URLs: https://wtafiles.wtatennis.com/pdf/draws/{year}/{id}/{MDS|QS|MDD|QD}.pdf
- `calendar_wta_2026.csv`: 55 completed entries in official WTA Tour calendar (including four Grand Slams, United Cup and Finals), and 67 unique completed WTA 125 events, independently matching the WTA season wrap. A featured Limoges card duplicated an event already in the calendar; counted once.
- `expectations_2026.json`: official count references and scope. ATP's 63 is an announced calendar total, not a verified final count; Challenger remains unresolved. Every season must have its own reconciled inventory. 2020–2025 not yet imported.
- `import_draws.py`: reads local authorized PDFs with Poppler `pdftotext -layout`, checks season and draw heading, extracts candidate rows from explicit withdrawal/retirement columns, includes literal evidence, page, source URL and SHA-256. Retains blank/unresolved reason and leaves player IDs unresolved until verified. A W/O is not necessarily an injury; a qualifying withdrawal for promotion is not evidence of injury. Unknown layout or missing page columns is review-required.
- Audit separately counts calendar tournaments, tournaments with one or more PDFs read, tournaments with all applicable slots resolved, candidate draw slots, status by modality, and candidate incidence rows. A 404 is unresolved, not proof that a draw did not take place. A non-applicable draw requires explicit official evidence. Completion requires an independently reconciled calendar and all applicable PDF slots resolved with verified source receipts.
- Archive each version by SHA-256; local report includes provenance and candidates. Do not publish PDFs or candidate medical rows in the repository. This importer does not yet resolve player IDs or deliver notices.

## Access and retrieval

WTA terms restrict automated and mass collection without written permission: https://www.wtatennis.com/terms-and-conditions. Do not run automatic extraction from the site unless appropriate authorization is obtained. Commercial reuse must be checked separately. For authorized local copies, no network is necessary. `fetch_authorized.py` is an optional bounded retrieval helper for written-authorized access only; no bypass of 403/429; do not use it to collect restricted content. The permission reference is an operational prerequisite, not verification by the software.

## Run

Requires Python 3.9+ and Poppler `pdftotext` installed. Use provider-certified receipts for locally downloaded PDFs:

```sh
python3 -m unittest -v
python3 import_draws.py --calendar calendar_wta_2026.csv --expectations expectations_2026.json --input input --archive archive --observations observations.json --output audit.json
```

Local placement: `input/WTA/2026/2012/MDS.pdf`, etc.; `observations.json` is a list of records with circuit, year, tournament_id, draw, source_url, http_status, sha256, retrieved_at (or retrieved_on). A file present without a matching HTTP 200 source receipt and SHA-256 can be read locally but cannot certify coverage. For non-applicable, set the relevant CSV draw to no and add a column such as QD_evidence with the official supporting reference. Avoid keeping raw PDFs and private audit output in Git.

## Status — 2026-12-26

See `PILOT_2026.md`. Six real WTA/WTA125 PDFs read, two QD URLs returned 404; 17 offline tests pass. ATP/Challenger layout validation against real PDF bytes, the full calendar archive 2020–2026, verified applicability, identity resolution and MTO/Telegram integration remain pending. Do not treat this pilot as complete historical coverage.
