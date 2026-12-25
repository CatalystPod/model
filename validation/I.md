# Validation record · Epic I

Revision 0.1, 2026-12-25 · Independent review **not started**

| Criterion from #72 | Evidence | Author result |
|---|---|---|
| Trace a serialized part through substitution, assembly, test, installation and quarantine | Trace below, on synthetic data | Met on paper |
| Every package has a reviewed disposition or a stop decision | Four holds. **No review yet** | Not met |
| Independent trace of one normal and one failure case | Written below for the reviewer | Not met until traced by someone else |

## Serialized part trace

| Step | Normal: supply PSU-0102, lot L-PSU-8 | Failure: supply PSU-0101, lot L-PSU-7 |
|---|---|---|
| Source | Authorised channel, lot recorded | Same |
| Substitution | None | A shortage proposes EX-PSU-24A. I1 suspends AP-01 to AP-06 and blocks release. The original part is used instead |
| Assembly | Traveler scans serial and lot (I3) | Same |
| Test | AT-01, AT-07 and AT-32 pass (I4) | Same |
| Installation | CTL-0002 in POD-0002, Site B | CTL-0001 in POD-0001, Site A |
| Notice | None | Maker withdraws the lot. The M4 trace finds four units, one with an unknown lot |
| Quarantine | – | Site A plans an attended swap. Depot and returned units are locked away |
| Retest | – | AT-01, AT-07 and AT-32 repeat, because the separation review of the trip covers this controller |
| End | In service | CP-N4 record, closed only with all receipts |

**No test in this table has been performed.** The records are examples.

| Role needed | Name | Date | Result |
|---|---|---|---|
| Quality lead | | | |
| Configuration manager | | | |
| Industrial engineer | | | |
