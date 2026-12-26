# PDFInfo pilot — 26 December 2026

## Calendar reconciliation

Source: official WTA calendar filtered to 2026 and all statuses; extracted unique tournament IDs from completed cards.
- WTA Tour: 55/55 calendar records (18 WTA 500 incl. United Cup, 22 WTA 250, 10 WTA 1000, four Grand Slams, one Finals).
- WTA 125: 67/67 calendar records; official WTA season wrap confirms 67 events. One featured duplicate (Limoges) was removed.
- ATP: 63 announced (59 + four Grand Slams), not verified final count. ATP results archive and one official ATP QD URL returned HTTP 403 to the direct client. No bypass attempted. Challenger: final calendar count not verified.

## Actual PDF reader validation

Two tournaments, Berlin WTA 500 (ID 2012) and Valencia WTA 125 (ID 2061).
Each official WTAfiles candidate was individually checked as a sample:

| Draw | URLs checked | Actual local PDFs read | 404 unresolved |
|---|---:|---:|---:|
| MDS main singles | 2 | 2 | 0 |
| QS qualifying singles | 2 | 2 | 0 |
| MDD main doubles | 2 | 2 | 0 |
| QD qualifying doubles | 2 | 0 | 2 |
| Total | 8 | 6 | 2 |

The six PDF bytes were verified as PDF, parsed using Poppler and stored locally by hash. Eight candidate incident rows were extracted from the four singles/qualifying files, including non-medical qualifying withdrawals. The two doubles files had identifiable incident columns and no visible rows. No individual player is matched automatically; all candidates need review.
 
Across the official WTA + WTA125 calendar: 122 tournaments; 488 candidate slots (not 488 guaranteed publications). Two tournaments with any document read; zero all-four resolved; 6 read, 2 missing_404, 480 pending. 17 automated tests passed. No raw PDF or medical candidate rows stored in GitHub.

Sources:
- https://www.wtatennis.com/tournaments?status=all&year=2026
- https://www.wtatennis.com/tournaments/wta-125?status=all&year=2026
- https://www.wtatennis.com/news/4627088
- https://www.atptour.com/en/news/2026-atp-tour-calendar-announced
- PDF samples: https://wtafiles.wtatennis.com/pdf/draws/2026/2012/MDS.pdf, https://wtafiles.wtatennis.com/pdf/draws/2026/2012/QS.pdf, https://wtafiles.wtatennis.com/pdf/draws/2026/2012/MDD.pdf, https://wtafiles.wtatennis.com/pdf/draws/2026/2061/MDS.pdf, https://wtafiles.wtatennis.com/pdf/draws/2026/2061/QS.pdf, https://wtafiles.wtatennis.com/pdf/draws/2026/2061/MDD.pdf.

Next acceptance gate: verified authorized archives, actual ATP/Challenger document tests, official format evidence for QD, then full 2020–2026 calendar reconciliation. Never treat missing/inaccessible source as zero incidents.
