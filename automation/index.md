# Industrial AI and automation

Epic G, issue [#70](https://github.com/CatalystPod/model/issues/70). Status: **draft, provisional, not independently reviewed**.

Software may observe, diagnose and suggest. A person decides, and a person acts at the plant's own interface. No agent holds a credential that can change equipment.

| Package | Issue | Result so far |
|---|---|---|
| [G1](G1.md) | [#19](https://github.com/CatalystPod/model/issues/19) | Permission and approval contract, with denial cases |
| [G2](G2.md) | [#34](https://github.com/CatalystPod/model/issues/34) | Neither tested method meets the proposed targets, even on synthetic data |
| [G3](G3.md) | [#54](https://github.com/CatalystPod/model/issues/54) | Fixed priority stays the baseline. Other policies are shadow only. |

## How a suggestion travels

```mermaid
sequenceDiagram
  participant GW as Read-only gateway
  participant AG as Agent (read and draft only)
  participant GT as Proposal gate (site)
  participant OP as Authorised person (on site)
  participant HM as Plant interface
  GW->>AG: observations with quality and age
  alt evidence missing or stale
    AG-->>AG: abstain and record why
  else evidence sufficient
    AG->>GT: POST /proposals
    GT->>GT: check scope, bounds, evidence, rate, local state
    GT->>OP: proposal with evidence and uncertainty
    OP->>GT: approve, reject or veto
    GT->>GT: recheck local state
    GT-->>OP: record of the decision, with no command in it
    OP->>HM: acts, or does not
  end
```

The last arrow is a person using a separate system with their own credentials.

## Boundaries that hold across all three packages

1. Protection (Z0) is not an input that can be tuned or an output that can be reached. A latched trip blocks any proposal for that asset.
2. The rule-based method is always available and is the comparison point for any model.
3. Missing evidence gives an abstention. It never gives a default value.
4. No performance claim is made from synthetic data. A claim needs held-out field evidence.
5. Losing the WAN, the agent or the whole advisory service changes nothing about how the plant runs.

Assumptions PA-01 to PA-08 in [../software/index.md](../software/index.md) apply here. Shared contract rules are in [../software/conventions.md](../software/conventions.md).

Epic records: [validation](../validation/G.md) and [decision](../decisions/G.md).
