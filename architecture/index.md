# Architecture and strategy baseline (Epic A)

Issue #64 · revision 1 · proposed. Nothing here is accepted until a human outside the authoring session reviews it.

| Package | Issue | Result | State |
|---|---|---|---|
| [A1](A1.md) Sources and capacity | #1 | Arithmetic confirmed; premises rejected for sizing | Archive inputs missing |
| [A2](A2.md) Workload envelope | #2 | Four cards; none qualifies for a pilot | Buyer evidence missing |
| [A3](A3.md) Requirements ledger | #3 | Schema, validator, two traces, seeded defects | Ready for review |
| [A4](A4.md) Interfaces and authority | #6 | 29 interfaces (one reserved and disabled), twelve safety actions, federated ownership | Draft hazards merged (#5); independent safety review missing |
| [A5](A5.md) Economics | #4 | Colocation cheaper throughout | Quotes missing |
| [A6](A6.md) Agent roles | #45 | Fourteen roles, six access traces | Waits for #19 |

Shared data: [`components.json`](components.json), [`interfaces.json`](interfaces.json), [`agent-roles.json`](agent-roles.json).

## Environment variants

| ID | Use | Status |
|---|---|---|
| `ENV-EARTH-EDGE` | Compact, up to 40 kW IT | Conditional study baseline |
| `ENV-EARTH-20` | 20 ft ISO-derived | Possible shell for the compact module; rejected for six nodes |
| `ENV-EARTH-40` | 40 ft ISO-derived | Conditional with racks across the module |
| `ENV-EARTH-PB` | Purpose-built, wider | Study alternative |
| `ENV-SUBSEA`, `ENV-ORBIT` | Research only | No parts carry over without requalification |

## Two traces across packages

**Normal.** WL-04 card → `REQ-A2-001` accepted share → `CMP-SERVER`, `CMP-NETWORK` → `IF-ELEC-05`, `IF-AIR-01`, `IF-DATA-01` → `VER-A2-001`, a 30-day trial →
A5 unit cost → J4 decision. It stops today at the workload gate.

**Failure.** All cooling lost → `REQ-J3-001` → SA-07 by `CMP-THERMAL-LIMITER`, no network → `VER-J3-001` → J3 exercise E3 → J5 budget. It stops today at the unreviewed
thermal transient (#17), an unselected trip sensor (#47) and the missing independent hazard review (#5).
