# Orbital payload research

Epic [#75](https://github.com/CatalystPod/model/issues/75). Revision 0.1, 2026-12-25. **Draft for independent review. Programme disposition: [HOLD, with general compute stopped](../decisions/L.md).**

An orbital use case must justify payload mass, power, heat rejection, autonomy, disposal and cost together. None does yet. Processing large science data at its source is the only case worth more study.

| Record | Issue | Question | Present answer |
|---|---|---|---|
| [L1](L1.md) | #59 | Does onboard beat ground? | Science conditional, Earth observation no at 300 GB/day, general compute stopped |
| [L2](L2.md) | #60 | What must a host and launcher accept? | 96 kg allocated. No host data, so no compatibility claim |
| [L3](L3.md) | #61 | Do power and heat close? | 500 W closes to 45 % duty with 1.5 m² of radiator |
| [L4](L4.md) | #62 | Can the electronics survive and recover? | Recovery route defined. All part evidence missing |
| [L5](L5.md) | #63 | Do links and autonomy close? | Two missed passes clear in five at 70 % load |

Supporting files: [interfaces](interfaces.md), [risks](risks.md), [evidence](evidence.md), [obligations](obligations.csv), [hazards](hazards.csv), [draft requirements](../requirements/ledger/L.json), [risk data](../risk-register/L.json), [remote re-energisation hazard case](../shared/remote-reenergisation.md), [integration review](../validation/L.md), [information contracts](../shared/information-contracts.md).

```mermaid
flowchart LR
  W["#2 workload, #4 economics"] --> L1
  L1 -->|power, volume| L2
  L2 -->|mass, orbit| L3
  L3 -->|duty| L1
  L2 -->|shielding, orbit| L4
  L3 -->|duty, trips| L5
  L4 -->|recovery time| L5
  L5 -->|link capacity| L1
  S["#5, #7, #8"] --> L4
  S --> L5
```

## Reproduce

```bash
python3 -m unittest -v tests/test_space.py
```

Python 3.10 or later, standard library only. The tests check that the committed result files regenerate exactly, and that L1 uses L2's mass, L3's duty and L5's capacity.

## Boundaries

Separate physical baseline. No terrestrial or subsea rating carries over. Nothing here is a flight design, a survival claim or a readiness claim.
