# Orbital interface-control specification

Revision 0.1, 2026-12-25. **TBD** needs the named owner. No host exists, so every value below is a payload-side need, not an agreement.

| ID | Interface | From → to | Must be defined | Payload-side value | Owner role |
|---|---|---|---|---|---|
| LI-01 | Mechanical mount | Payload → host | Mass, centre of mass, inertia, bolts, flatness | 96 kg with its power and heat share (L2) | Host |
| LI-02 | Launch loads | Launcher → stack | Loads, vibration, shock, first mode | Contracted provider's current guide | Launch provider |
| LI-03 | Power | Host → payload | Voltage, average, peak, inrush, trip | 500 W compute at 45 % duty, 10 % idle | Host |
| LI-04 | Power cut | Host → payload | Hardware switch, held off by default | Host can always remove power | Host |
| LI-05 | Heat | Payload → radiator | Heat, conductance, interface limit | 648 W peak, 60 W/K, 50 °C assumed (L3) | Thermal |
| LI-06 | Survival heat | Host → payload | Power, set point, redundancy | 150 W at −10 °C assumed | Host |
| LI-07 | Attitude | Host ↔ payload | Pointing, jitter, forbidden attitudes | X-band class only (L2) | Host |
| LI-08 | Data | Payload → host radio | Rate, protocol, storage | 100 GB/day design case (L5) | Host |
| LI-09 | Command | Operator → payload gate | Authentication, counter, expiry | Rules C1 to C6 (L5) | Security |
| LI-10 | Time | Host → payload | Accuracy, loss behaviour | Error bound required for C4 and C5 | Host |
| LI-11 | Health | Payload → host | One-way status | No command path back to the bus | Host |
| LI-12 | Radiation | Host → payload | Dose-depth and particle spectra, structure shielding | TBD (L4-I01 to I05) | Radiation assurance |
| LI-13 | EMC | Both | Emission and susceptibility | TBD by contract | Host electrical |
| LI-14 | End of life | Payload → operator | Battery path open, stored energy safe | Payload dead must not block disposal | Operator |

## Change rule

A change to LI-03, 05 or 06 reruns L3. LI-01 reruns L1 and L2. LI-08 reruns L1 and L5. LI-12 reopens every L4 item. The table is not a baseline until a host signs it.
