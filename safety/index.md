# Epic M · Safety, cybersecurity and regulatory evidence

Issue [#76](https://github.com/CatalystPod/model/issues/76) · Revision 0.1, 2026-12-25 · **State: HOLD. No package has an independent review.**

| Package | Issue | Main result | State |
|---|---|---|---|
| [CP-M1](M1.md) hazards and safeguards | #5 | 31 hazards, 30 in class H; protection must work alone; reset only at the equipment | Hold |
| [CP-M2](../regulatory/M2.md) obligations | #7 | Germany and Virginia compared; 7 questions block release | Hold |
| [CP-M3](../security/M3.md) trust zones | #8 | 12 zones, 23 conduits; no path from tenants to plant or BMC | Hold |
| [CP-M4](../supply-chain/M4.md) supply chain and incidents | #23 | A signed fallback can still be refused | Hold |

## Shared interface

| Rule | Set in | Used in |
|---|---|---|
| Trip works without network; reset at the equipment | M1 | M3 zone Z0, I4 tests AT-01 and AT-03, N1 alarm AL-03 |
| Remote staff can only ask for a trip or less load | M1 authority | M3 conduits C19, C11 and C18, N1 alarm AL-06 |
| Fleet services and AI may only advise. A named person starts every plant request | M1 authority | M3 conduits C10, C11, C18 and C23, cases N25 to N28 |
| Substituted safeguard part loses its approval | M1 SR-19 | M4, I1, I2 |
| Site silence is a critical event | M1 SC-12 | N1 AL-04 |
| Fallback must be trusted today | M4 | N3 rollback |

## Main unresolved risks

| Risk | Owner to appoint | Release effect |
|---|---|---|
| Battery gas control conflicts with agent retention (SAFETY-CONFLICT-1) | Fire protection engineer | No battery in the IT volume |
| Heat can reach a limit about 6 s after total cooling loss in the first module (draft figure), and a generator needs about 20 s, far faster than any person | Functional safety and thermal engineers | No energisation without a proven automatic limiter |
| No released configuration. The 32.4 kW first module and the larger reference cases must not be mixed | Session 1 with #6 and #13 | No design basis |
| No limiter trip point or proof of independence | Functional safety engineer | No energisation |
| No site, seller or signatory | Project owner | No product placement or permit |
| No approved protection and earthing study | Electrical protection engineer | No energisation |
| Standards and laws not read in full text | Regulatory specialist | No compliance statement |
| Cyber model not tested on devices | OT security engineer | No fleet connection |

## Dissent and alternatives kept open

- **Needs a human safety decision.** Session 6 wants signed remote commands for restart, permitted re-closing and leaving safe mode at uncrewed subsea and orbital sites. SR-03 and SR-04 forbid this for the land pod, and they stay unchanged. Session 6 keeps a separate draft hazard case. Until qualified people decide, no remote re-closing is allowed anywhere.
- Battery in a separate compartment against no lithium-ion battery at all. The author prefers either to a shared volume.
- No remote supplier access to controllers slows repair. Operations may ask to revisit it with evidence.
- Germany and Virginia are examples. The owner may choose others.

See [validation](../validation/M.md) and [decision](../decisions/M.md).

See also the [risk register](../risk-register/M.json) and [requirement ledger](../requirements/ledger/M.json).
