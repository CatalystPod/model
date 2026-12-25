# Integration review: epic H, digital product and simulation (#71)

Status: draft 0.1.0, 2026-12-25. Author's own review. **An independent reviewer must repeat both traces before the epic can close.**

## Packages

| Package | Validation | Proposed disposition | Reviewed |
|---|---|---|---|
| #20 H1 | [H1](H1.md) | Accept as schema 0.1.0 for trial use | No |
| #35 H2 | [H2](H2.md) | Accept STEP and manifest; repeat for #11 geometry | No |
| #36 H3 | [H3](H3.md) | Accept the method; results stay uncorrelated | No |
| #37 H4 | [H4](H4.md) | Accept after a joint test with #24 | No |

## Normal case

| Step | Package | Evidence |
|---|---|---|
| Requirement `REQ-SYN-001@1` | H1 | Pinned revision |
| Position TT-101, serial `u-rtd-2`, revision B | H1 | Approved substitute |
| Commissioning test and simulation S2 linked | H1, H3 | One physical-type record (synthetic), one simulated |
| Reading shown under that serial | H4 | State *measured* |
| Model shown as *uncorrelated* | H3, H4 | Not presented as proof |

## Failure case

| Step | Package | Evidence |
|---|---|---|
| The removed sensor `u-rtd-1` still reports | F2, H4 | Reading arrives, marked good |
| The graph says `u-rtd-2` is fitted | H1 | Install record |
| The twin shows *identity conflict*, no number | H4 | Both serials named |
| Someone tries to correct it through the twin | H4 | 405, `READ_ONLY` |
| The fix is a new install record, or finding the wrong device | H1 | Old records stay |

Both run in `tests/test_epic_traces.py` on synthetic data. They show that the packages fit together, not that hardware works.

## Findings from the integration review

1. **S2 assumes fixed battery energy, and a cell model disagrees at high power.** Recorded as RSK-H-004.
2. **Lots and serial ranges are missing**, and #7 needs them.
3. **One assumption joins H1 to #24:** `installation_id` is the install record. The platform draft agrees, and issues the ID.
4. The simulations model `SYN-MOD-IT/A` and `SYN-MOD-COOL/A`, which are placeholders. No result refers to a real configuration, and each is flagged uncorrelated.

## Open evidence

| Item | Needed from |
|---|---|
| Reviewed identifiers | #3, #6 |
| Enclosure geometry | #11 |
| Power, cooling and structural inputs | #13, #16, #28 |
| Observation fields | #24 |
| First physical comparison | Heater test in H3 |
| Real inventory import | A redacted rack |

## Reviewer record

| Reviewer, discipline | Date | Commit | Trace repeated | Discrepancies | Disposition |
|---|---|---|---|---|---|
| *pending* | | | | | |
