# Validation record · Epic N

Revision 0.1, 2026-12-25 · Independent review **not started**

| Criterion from #77 | Evidence | Author result |
|---|---|---|
| Trace one fault from alarm to verified repair, restoration and final disposition | Trace below, on synthetic data | Met on paper; no operator has walked it |
| Every package has a reviewed disposition or a stop decision | Four holds. **No review yet** | Not met |
| Independent trace of one normal and one failure case | Written below for the reviewer | Not met until traced by someone else |

## Fault trace

| Step | Normal: circulation pump fails | Failure: site controller fails and its backup is corrupt |
|---|---|---|
| Alarm | AL-13, redundancy lost. 15 min to acknowledge | AL-04, site silent. Shift lead takes over |
| Safe state | Second pump runs. Limiter ready | Limiter works alone. Nobody resets remotely |
| Attend | Planned within 8 h | PIC and second person |
| Diagnose | Vibration trend, isolation permit | Readings by hand. Protection tested first |
| Part | Spare on site: about 9 h without redundancy. With an 8 week lead: about 1,352 h | Spare controller with approved revision and firmware |
| Repair | Isolate, drain section, replace, new seals | Newest project fails its hash. The previous signed project is loaded, attended |
| Retest | Pressure hold, changeover test | Separation check, trip test, inventory comparison |
| Return | Mechanical lead and PIC | Functional safety engineer and PIC. New command epoch; queued commands refused |
| Record | Real times go to N2 data | Incident record (CP-M4), exercise of the backup plan reviewed |
| Disposition | Old pump: fluid drained, recycler receipt | Old controller: identity revoked, memory sanitized, receipt. Any missing item keeps it open |

| Role needed | Name | Date | Result |
|---|---|---|---|
| Site operations manager | | | |
| Reliability engineer | | | |
| Environmental specialist | | | |
