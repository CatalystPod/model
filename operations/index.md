# Epic N · Operations and asset lifecycle

Issue [#77](https://github.com/CatalystPod/model/issues/77) · Revision 0.1, 2026-12-25 · **State: HOLD. No site may open on these plans.**

| Package | Issue | Main result | State |
|---|---|---|---|
| [CP-N1](N1.md) staffing and command | #41 | Local PIC commands; a silent site is alone for 85 min in one scenario and possibly longer; eight trained PICs per site group | Hold, needs reviewed #26 |
| [CP-N2](N2.md) reliability and spares | #42 | Shared causes outweigh extra units; stock hose sets, limiter and controller | Hold |
| [CP-N3](N3.md) backup and recovery | #43 | Six of eleven draft recovery targets are missed on base assumptions | Hold, needs reviewed #27 |
| [CP-N4](N4.md) end of life | #44 | One missing receipt or live credential keeps a record open | Hold |

## Conflicts found between packages

| Conflict | Resolution proposed |
|---|---|
| N3 clocks start on arrival, but N1 shows 85 min before arrival in one scenario | State both. Real restore time = arrival + restore |
| N2 stops the pod when the limiter fails, so the remote desk needs a way to remove load | AL-12 asks for it at once; CP-M3 conduits C19, C11 and C18 carry the request |
| N4 destroys key copies for encryption erase, while N3 keeps keys in offline backups | Destroy the asset's key in every vault copy, or use another erase method |
| N3 wants two custodians, N1 sends a PIC and a second person | Train at least one responder pair per site group as custodians |

## Main unresolved risks

| Risk | Owner to appoint |
|---|---|
| Alarm classes agree with an unreviewed draft only | Site operations with #26 |
| Plant command epochs exist only in a draft of #47 | #47 with functional safety |
| Pilot cannot carry its own round-the-clock team | Project owner with #4 |
| No field data for any reliability input | Reliability engineer |
| No exercise held, no restore tested | Site operations |

See [validation](../validation/N.md) and [decision](../decisions/N.md).

See also the [risk register](../risk-register/N.json).
