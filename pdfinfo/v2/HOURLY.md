# Hourly local PDFInfo job

Requested cadence: one scan per hour. This is a local import job, not a way to bypass a website block. ProTennisLive returned HTTP 403 with Cloudflare error 1010 on a direct request to a valid Queen's 2026 qualifying doubles PDF. An hourly delay cannot resolve that browser/client signature rejection. Do not retry the denied endpoint periodically or disguise a client as a human browser. Obtain an authorized feed or file archive first.

Run in an environment that can access authorized locally delivered PDFs, with an official reconciled ATP/Challenger calendar (not the WTA-only example), Python and Poppler. Example crontab entry (replace placeholders with actual paths, verify host permissions and create the log directory):

```cron
0 * * * * /usr/bin/python3 /path/pdfinfo/v2/scan_hourly.py --circuit ATP --circuit CHALLENGER --calendar /path/calendar_atp.csv --expectations /path/expectations.json --input /path/authorized-pdfs --archive /path/archive --observations /path/receipts.json --output /path/audit.json --state /path/hourly-state.json >> /path/log/pdfinfo-hourly.log 2>&1
```

The job hashes candidate PDF paths, calendar, receipts and parser. If nothing changed and the previous report is intact, it skips the import; otherwise it re-audits local inputs, retains original versions by SHA-256, preserves draw coverage and writes the audit and checkpoint atomically. Use a single scheduler instance; the importer does not implement a distributed job lock. A missing ATP calendar is reported, not treated as an empty season. No outbound fetch is performed. The sample crontab is not installed; hosting and authorized delivery are pending.
