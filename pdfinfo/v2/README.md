# PDFInfo v2

Historical official draw ingestion, 2020–2026 initially. ATP, Challenger, WTA and WTA 125; include Grand Slams and other eligible competitions when official documents exist.

## Sources
- ATP: https://www.protennislive.com/posting/{year}/{id}/mds.pdf (also mdd.pdf, qs.pdf)
- WTA: https://wtafiles.wtatennis.com/pdf/draws/{year}/{id}/MDS.pdf (also MDD.pdf; QS.pdf requires verification)

## Acceptance criteria
- Build a complete season inventory from official calendars, including cancelled tournaments and explicit missing-document states.
- Archive original PDFs by SHA-256, record URL, retrieval time, HTTP status and document version.
- Extract Withdrawals and Retirements/W.O. with literal published reason, page and evidence; never infer injury from walkover alone.
- Resolve player IDs without guessing ambiguous names. Preserve source-specific IDs.
- Distinguish no incidents from failed extraction; retain ambiguous rows for manual review.
- Deduplicate versions while retaining provenance. Do not overwrite distinct incidents.
- Validate against manually annotated real ATP, Challenger and WTA PDFs before bulk ingestion.
- Keep original Java module unchanged until integration tests pass.

## Status
Scaffold only. Calendar inventory, downloader, parser, real-document tests and historical ingestion are not yet implemented or executed. No coverage claims until reconciliation against official calendars.
