# Power and energy systems: integration review

> Status: conceptual research, unreviewed. Not for fabrication, installation, energization or procurement. Input classes and sources are in [the input register](../calculations/physical/data/inputs.json). Most vendor figures were read as search excerpts and still need checking against the source document.

Epic: #67. Packages: [D1](D1.md), [D2](D2.md), [D3](D3.md), [D4](D4.md), [D5](D5.md).

## Single source failure

| Failure | Service effect | Protective functions |
|---|---|---|
| Utility loss | Battery, then generator | Kept on protected supply |
| Utility loss, generator fails | Orderly compute shutdown | Kept for 30 minutes by reserve |
| Utility loss, one string lost | Carried by the remaining strings only if a spare exists | Kept |
| One path lost, options A and B | **Compute outage** | Need their own supply |
| One path lost, options C and D | Served at full load on one path | Kept |
| Cooling supply lost while IT is on battery | **Thermal limit in under two minutes when air cooled** | Independent trip required |

The last row is the main cross-discipline finding. UPS runtime has no value if cooling is not carried with it.

## Traces

- **Normal case:** #12 load, D2 budget, meters M1, M4 and M7, then PUE in E1. Evidence stops at the missing meter accuracy specification.
- **Failure case:** generator refuses to start. D3 sequence, E3 thermal time, shed order in D5, controls reserve. Evidence stops at the missing discharge curve and OEM shutdown time.

## Disposition

No topology is selected. C and D stay as candidates and A as the low-cost reference. Every package is on a documented hold (see `decisions/`).
