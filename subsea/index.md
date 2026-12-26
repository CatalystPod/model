# Subsea feasibility and qualification

Epic [#74](https://github.com/CatalystPod/model/issues/74). Revision 0.1, 2026-12-25. **Draft for independent review. Programme disposition: [HOLD](../decisions/K.md).**

The question is whether submerged compute gives a customer something a coastal building cannot, after vessels, consents and removal are paid for. On present flagged inputs the answer is no.

| Record | Issue | Question | Present answer |
|---|---|---|---|
| [K1](K1.md) | #55 | Does it pay against land? | No crossing on baseline inputs, in either downtime case |
| [K2](K2.md) | #56 | Can the boundary be qualified? | Route defined. No evidence exists |
| [K3](K3.md) | #57 | Does cooling hold, and at what ecological cost? | Clean yes, fouled marginal, stagnant and fouled no. Ecology unknown |
| [K4](K4.md) | #58 | Is it safe and recoverable without access? | States and traces defined. Untested |

Supporting files: [interfaces](interfaces.md), [risks](risks.md), [evidence](evidence.md), [obligations](obligations.csv), [hazards](hazards.csv), [draft requirements](../requirements/ledger/K.json), [risk data](../risk-register/K.json), [remote re-energisation hazard case](../shared/remote-reenergisation.md), [integration review](../validation/K.md). Records shared with terrestrial sites are in [information contracts](../shared/information-contracts.md).

## How the packages depend on each other

```mermaid
flowchart LR
  W["#2 workload"] --> K1
  E["#4 economics"] --> K1
  K1 -->|recovery frequency| K2
  K1 -->|load| K3
  K3 -->|wall area, fouling, metal release| K2
  K2 -->|recovery method, leak cases| K4
  K3 -->|cooling limits| K4
  S["#5 safeguards, #8 zones"] --> K4
  K2 -->|refurbishment cost| K1
  K4 -->|cable and outage time| K1
```

## Reproduce

```bash
python3 -m unittest -v tests/test_subsea.py
```

Python 3.10 or later, standard library only. The tests also check that the committed result files regenerate exactly.

## Boundaries

This is a separate physical baseline. No terrestrial enclosure, cooling or protection value carries over. Nothing here is a vessel design, a depth rating, a deployment instruction or a claim of commercial viability.
