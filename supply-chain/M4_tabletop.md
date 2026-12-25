# CP-M4 tabletop: revoked controller release

**This is a written script by the author. No exercise has been held.** Times are script inputs, not performance claims. Synthetic data.

| Time | Event | Decision to record | Expected answer |
|---|---|---|---|
| T+0 | Supplier reports active exploitation of libtls 3.1 | When did we become aware, and who logged it? | T+0, product security lead |
| T+1 h | Trace lists 4 controllers, 3 owners, 1 depot spare | Is any unit unknown? | Yes, CTL-0004. Treat as affected |
| T+2 h | Does the flaw touch protection? | Who decides? | Functional safety engineer. The design keeps protection separate, but do not assume it. Until the as-built record shows no shared part, treat the trip as affected (SC-12) |
| T+3 h | Containment | Isolate from the DMZ, or stop the plant? | Isolate the DMZ link. Run on local control only with staff present, separation confirmed and readings checked by hand. Otherwise go to the safe state (SC-12) |
| T+6 h | Notification | Which duties apply? | Counsel checks DE-06 and DE-17. Early warning is due by T+24 h if DE-06 applies. Owners A, B and C are told now |
| T+8 h | Recovery proposal: go back to FW-2.0 because it is signed | Accept? | Refuse. Same flaw. FW-1.9 is the first candidate |
| T+12 h | FW-1.9 lacks a later control improvement | Who accepts? | Controls engineer lists the lost functions. Local PIC accepts operating limits |
| T+30 h | Site A restored | Which checks? | Image hash, new credentials, configuration comparison, limiter test, watch period with staff on site |
| T+40 h | Site C cannot be reached | What is its status? | Open. Phone call, then a visit. Do not close on silence |
| T+72 h | Second notice due if DE-06 applies | Content? | Affected products, severity, measures taken |
| Closure | Residual risk | Who owns it? | Named system owner. FW-1.9 needs a replacement date |

## Restoration checks

1. Installed image matches the approved hash.
2. Credentials and certificates that the affected unit held are replaced.
3. Configuration matches the approved record.
4. Independent protection passes its test.
5. Local readings match hand instruments.
6. No queued command runs after reconnection.

## Residual risk at the end of the script

| Risk | State |
|---|---|
| FW-1.9 also uses an older library (libtls 2.8) that has its own support limit | Open: check for known flaws before use |
| Site C firmware unknown | Open until inspected |
| Tenant or platform effects before containment | Open: needs log review |
