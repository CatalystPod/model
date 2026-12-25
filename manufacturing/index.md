# Epic I · Manufacturing and supply chain

Issue [#72](https://github.com/CatalystPod/model/issues/72) · Revision 0.1, 2026-12-25 · **State: HOLD. No manufacturing release exists.**

| Package | Issue | Main result | State |
|---|---|---|---|
| [CP-I1](I1.md) BOM and configuration | #21 | Every BOM difference needs one record; a substitution suspends approvals upward | Hold, waits for #18 and #20 |
| [CP-I2](../supply-chain/I2.md) suppliers | #38 | 16 candidates, none approved, no quotes; no confirmed enclosure for high density | Hold |
| [CP-I3](I3.md) pilot assembly | #39 | One flexible cell, at most 5 pilot units; factory test limits repeat volume | Hold, waits for #29 and #33 |
| [CP-I4](I4.md) factory acceptance | #49 | 44 safety and 9 performance checks; a test without an approved limit blocks release | Hold, waits for #15, #17, #32 and #48 |

Uses [CP-M4](../supply-chain/M4.md) for withdrawal and quarantine.

## Conflicts found between packages

| Conflict | Resolution proposed |
|---|---|
| The anchor kit ships loose (I1), so rack stability cannot be tested at the factory | AT-36 is a site test |
| The pilot sends a pod without a battery (I4), while the service BOM and PFMEA assume a complete unit | Battery installation is a separate site work package with AT-25 |
| Example alternates could be ordered in a shortage before safety review (I2) | I1 blocks the traveler until the deviation closes |

## Main unresolved risks

| Risk | Owner to appoint |
|---|---|
| Candidate data comes from search extracts | Procurement and discipline engineers |
| All station hours are assumed | Industrial engineer |
| Enclosure for high-density cooling has no source | #22 and #39 |
| A dependency between neighbouring parts that nobody recorded stays hidden | Configuration manager with #20 |

See [validation](../validation/I.md) and [decision](../decisions/I.md).

See also the [risk register](../risk-register/I.json).
