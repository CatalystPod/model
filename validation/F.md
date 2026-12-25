# Integration review: epic F, electronics and firmware (#69)

Status: draft 0.1.0, 2026-12-25. Author's own review. **An independent reviewer must repeat both traces before the epic can close.**

## Packages

| Package | Validation | Proposed disposition | Reviewed |
|---|---|---|---|
| #18 F1 | [F1](F1.md) | Accept as planning baseline; F1-09 on hold | No |
| #31 F2 | [F2](F2.md) | Accept after datasheet limits are read | No |
| #32 F3 | [F3](F3.md) | Accept as concept; prototype needed | No |
| #33 F4 | [F4](F4.md) | Keep dormant until F1-09 leaves hold | No |
| #47 F5 | [F5](F5.md) | Do not accept until a functional safety engineer rules on restart and per-load effects | No |

## Normal case

| Step | Package | Evidence |
|---|---|---|
| Requirement: show supply temperature with known quality | REQ-F2-001@1 | Budget ±0.250 K |
| 12.0 mA arrives, 1 s old, calibrated | F2 | 25.0 °C, good |
| Controller stays in RUN_AUTO | F5 | No transition |
| Twin shows the value under serial `u-rtd-2` | H1, H4 | State *measured* |

## Failure case

| Step | Package | Evidence |
|---|---|---|
| Requirement: a broken wire gives no value and no command | REQ-F2-002@1 | — |
| 0 mA arrives | F2 | No value, bad, `open_circuit` |
| Controller goes to FALLBACK | F5, T06 | One transition |
| An AI agent asks for a restart | F5 | Rejected, `actor_not_authorised` |
| Twin shows *bad*, no number | H4 | Reason kept |

A third check confirms that the firmware loaded in F4 is compatible, in the graph, with the board revision tested.

Both run in `tests/test_epic_traces.py` on synthetic data. They show that the packages fit together, not that hardware works.

## Findings from the integration review

1. **Restart after a power cut is unresolved.** The proposed rule keeps IT load off and lets cooling return under conditions. It needs a functional safety engineer. It blocks acceptance of F5.
2. **Trips remove IT heat and leave cooling running.** This is the safety draft's proposal. It needs a functional safety engineer and pumps that run without the controller.
3. **Every board and bought controller has an interface, trust owner, qualification scope and service path** in `modules.json`. The trust owner is a role, not a named person.
4. F4 applies only if the custom board goes ahead.

## Open evidence

| Item | Needed from |
|---|---|
| Load, voltage and topology | #12, #13 |
| Safeguards, trip response | #5, #17 |
| Autonomy and restart | #14 |
| Zone and key ownership | #8, #10 |
| Power-cut test on real flash | Prototype |
| Datasheet values | Reviewer with open network access |

## Reviewer record

| Reviewer, discipline | Date | Commit | Trace repeated | Discrepancies | Disposition |
|---|---|---|---|---|---|
| *pending* | | | | | |
