# PDFInfo / MTO integration

Target: integrate with toprank8/app-bot-telegram and back-java, preserving existing services until tested.

## Data contract
Historical incident: source circuit, tournament ID, season, draw type, player source ID (nullable), raw player name, incident type, event date (nullable), published reason (nullable), PDF URL, SHA256, page, evidence, review status.
Live MTO: provider (Bwin or William Hill), provider event ID, player source ID or unresolved name, observed UTC timestamp, phase (start/end/unknown), provider message ID or stable deduplication key.

## Integration
Resolve players through verified cross-provider mappings; ambiguous names must not auto-match. Query historical incidents strictly preceding live observation. Return source links and dates. Never infer the current MTO reason from historical incidents. Keep source observations separate and deduplicate only with verified event identity. Publish a read-only history endpoint for existing Telegram and frontend consumers. Do not expose credentials or private medical records.

## Acceptance gates
1. Reconcile official season calendars 2020–2026 and report missing documents.
2. Test parsers against annotated real ATP, Challenger and WTA draws.
3. Verify Bwin and William Hill live source access and replay captured permitted events.
4. Test identity collisions, duplicate messages, missing start/end, unknown reasons, PDF revisions and unavailable sources.
5. End-to-end test: replay MTO, resolve player, retrieve prior official incidents, display source links in Telegram without claiming current diagnosis.
6. Run regression tests for existing Java services before merge.

Status: specification only; implementation, live access and end-to-end tests pending.
