# Integration review · Epic K

Author self-check, 2026-12-25. **Independent trace still required by #74.**

## Normal case: a warm season with growth on the wall

| Step | Record | Value |
|---|---|---|
| Load | K1 | 250 kW IT |
| Heat to sea | K3 | 267.5 kW |
| Coolant with fouling at 25 °C | K3 | 43.0 °C against an assumed 45 °C limit |
| State | K4 | S1. S2 alert must sit below 45 °C, so margin is under 2 K |
| Service need | K1, K4 | Yearly inspection by ROV. **K1 charges recovery visits only** (see F-1) |
| Acceptance evidence | K2 G5, K3 field data | Missing |

## Failure case: enclosure alarm

| Step | Record | Value |
|---|---|---|
| Detect | KI-10 | Two of three sensors, or pressure out of band |
| Local action | K4 S6 | Trip and lock out, with no link |
| Shore action | KI-03 | Open and earth |
| Recover | K2 matrix | Leak row, recovered state: treat as pressurised and energised |
| Cost | K1 | Held as 5 % a year of one campaign and its outage |
| Return to service | K2 G4 | Boundary evidence renewed |
| Acceptance evidence | A3 tank test | Missing |

## Findings between packages

| ID | Finding | Effect | Disposition |
|---|---|---|---|
| F-1 | K4 asks for a yearly inspection, but K1 does not price it | K1 **understates** subsea cost | Leave visible. It strengthens the hold. Price it when #4 inputs arrive |
| F-2 | K1 emergency reserve excludes the cost of a replacement module | Understates subsea cost | Same |
| F-3 | K3 fouled margin of 2 K leaves little room for an S2 alert | Load shed likely in warm seasons, not priced | Needs more area or a lower load |
| F-4 | K1-A20 lets marine work scale slowly with size and holds shore, cable and permit cost fixed | Flatters large subsea sites | Reviewer to replace with quotes |
| F-5 | K1-A12b and A16d leave out IT, voyage and interruption cover, disposal and seabed restoration | Understates subsea cost | Same as F-1 |
| F-6 | Agent review found undisclosed inputs, no weather standby at installation and no routine downtime subsea | Baseline gap at 250 kW rose from $1.86M to $1.94M | Fixed. Disposition unchanged |
| F-7 | Agent review found a remote route out of lock-out and two answers for link loss | Unsafe state logic | Fixed in K4. Needs the safety reviewer |
| F-8 | #5, #7 and #8 outputs are not merged | Safeguard and zone names are provisional | Re-check when released |

Every known omission in F-1, F-2, F-4 and F-5 favours subsea, and the baseline still shows no crossing.

| Acceptance criterion (#74) | State |
|---|---|
| Credible boundary, shore interface and advantage after vessel cost | **Not met.** No advantage shown |
| Reviewed disposition or documented stop decision for each package | Drafted. Review missing |
| Independent trace of one normal case and one failure | Author trace only |
