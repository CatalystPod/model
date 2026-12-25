# Validation G: industrial AI and automation

Epic [#70](https://github.com/CatalystPod/model/issues/70) · [Overview](../automation/index.md) · [Decision](../decisions/G.md)

**No package has been independently reviewed. No issue is ready to close.**

## Epic criteria

| Criterion | Evidence | Status |
|---|---|---|
| An untrusted recommendation cannot override protection or local authority | [G1](G1.md) D07, D08, D10, D11, D19 and D21; no write function exists | Shown in models. The network barrier belongs to [#8](https://github.com/CatalystPod/model/issues/8). |
| Every package has a reviewed disposition | [Decisions](../decisions/G.md) | Proposed only |
| Independent trace of one normal case and one failure | [Traces](B.md#normal-case), run by the author | Independent trace not done |

## Same scenarios for rules and prediction

| Question | [G2](G2.md) diagnosis | [G3](G3.md) scheduling |
|---|---|---|
| Same inputs for each method? | Yes, same seeds and cases | Yes, same jobs and traces |
| Did prediction add something? | About 10 hours more warning on slow faults | 7 to 13 percent lower cost, partly because it completed less work |
| What did it cost? | 153 false alarms in 180 harmless shifts, against 28 | One more missed deadline in each connected trace |
| When evidence is missing? | Abstains; no alerts in 360 episodes | Falls back to fixed priority |
| Outcome | Held | Shadow only |

In both packages the simple rule remains the baseline.

## Changes made after seeing results

Both G2 and G3 were changed once after a first run. Each validation record says what changed and what did not. A reviewer should weigh the figures with that in mind.

## Combined risks

| Risk | Owner (role) |
|---|---|
| Synthetic results quoted as performance | Product lead |
| People treat shadow output as instruction | Safety lead |
| Approval becomes routine | Operations lead |
| Agent hosts gain a route to Z2 by a later change | OT security lead |
