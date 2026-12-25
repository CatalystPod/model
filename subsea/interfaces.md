# Subsea interface-control specification

Revision 0.1, 2026-12-25. Values marked **TBD** need the named owner. A blank is never permission to assume the terrestrial value.

| ID | Interface | From → to | Must be defined | Current value | Owner role |
|---|---|---|---|---|---|
| KI-01 | Shore power | Shore conversion → cable | Voltage, AC or DC, fault level, earthing, harmonics | TBD. Load is 267.5 kW at the module for a 250 kW case, before cable loss (K3) | Marine electrical |
| KI-02 | Return path | Module → shore | Conductor and monitoring | Dedicated conductor. Seawater return excluded (K4) | Marine electrical |
| KI-03 | Shore isolation | Operations → cable | Open, earth, prove dead | Shore can always open | Duty holder |
| KI-04 | Fibre | Module ↔ shore | Pair count, loss budget, test wavelength | Two pairs for equipment failure. **Not route diversity** | OT network |
| KI-05 | Wet-mate connector | Cable → module | Voltage, current, mates, handling envelope | Catalogue limits only (K-E10, K-E11) | Marine electrical |
| KI-06 | Penetrator | Connector → dry side | Pressure, voltage, leak path, replacement | TBD under K2-Q04 | Pressure |
| KI-07 | Heat | Compute → seawater | Heat, coolant limit, fouled area ratio | 267.5 kW, 45 °C assumed, 0.89 m²/kW at the fouled case | Thermal |
| KI-08 | Foundation | Module → seabed | Loads, settlement, scour, removal | TBD under K2-Q06 | Geotechnical |
| KI-09 | Recovery | Module ↔ vessel | Lift points, drained and flooded mass, sea state | TBD under K2-Q07 | Naval architect |
| KI-10 | Leak and pressure sensing | Boundary → local trip | Sensors, voting, trip point, proof test | Two-of-three proposed. Values TBD | Safety |
| KI-11 | Local isolation | Local trip → power | Fail-open, lock-out, no remote override | Behaviour set in K4 states S2, S5 and S6 | Safety |
| KI-12 | Status telemetry | Module → shore | Records, rate, gap markers | Uses the [shared contract](../shared/information-contracts.md) | OT operations |
| KI-13 | Environmental monitoring | Field sensors → regulator | Parameters, rate, trigger | From the consent | Ecologist |

## Change rule

A change to KI-05 to KI-11 reopens the matching K2 or K4 gate. The table is not a release baseline until each owner role has a named person.
