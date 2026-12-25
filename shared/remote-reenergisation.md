# Remote re-energisation of an unattended asset

Revision 0.1, 2026-12-25. **Draft. Not reviewed and not in force.** It needs an independent safety reviewer, and radiation and marine electrical reviewers for their parts.

## Why this exists

The terrestrial draft (issue #5, SR-03 and SR-04) forbids any remote close or reset, because a person must check at the equipment that nobody is inside. Nobody can do that on the seabed or in orbit. **This work does not claim to meet SR-03 or SR-04.** It proposes a separate rule, limited to the state in which no person can be exposed.

## When it may apply

| Asset state | People who could be exposed | Rule |
|---|---|---|
| Design, integration, test, transport, on land or on deck | Assembly, launch, vessel and recovery crews | **Terrestrial rule in full.** No remote close |
| Being installed, lifted, inspected or approached | Divers, vessel and ROV crews, cable crews | Shore end open, earthed and locked. **No remote close** |
| Attached to a launcher, or before confirmed separation | Launch and range crews, other payload teams | Inhibited. **No remote close** |
| On the seabed, no operation planned nearby | Unplanned: divers, fishers, a cable-repair ship | Remote close only by the rule below |
| In orbit after confirmed separation, no crewed vehicle near | None expected | Remote close only by the rule below |
| Lifted or washed up, or position unknown | Anyone | Treat as energised and hazardous. **No remote close** |

## Rule for the two remote states

All must be true, or the unit stays off:

1. No lock-out is set. Leak, pressure, insulation and cooling-limit trips always lock out (K4).
2. The duty holder confirms in writing that no vessel, diver, cable or recovery work is in the area, or that no crewed vehicle or servicing is near. The confirmation expires.
3. The unit's own permissive is true, measured locally and not by the payload computer.
4. The command is authenticated, new, unexpired and names this asset.
5. The attempt count is not used up. Subsea: two. Orbital: one automatic latch-up retry per unit, by hardware.

## If the permissive is wrong

| | What it measures | If it is wrong | Limit on harm |
|---|---|---|---|
| Subsea | Insulation, leak sensors, internal pressure, coolant temperature | Power returns to a wet or damaged unit | Shore earth-fault protection trips separately. Attempts are limited. **Voltage in the water near a fault is not analysed** |
| Orbital | Rail current, part temperature, trip count | Power returns to a damaged part | Host switch trips again. The unit retires. **Damage to the bus is not ruled out until LI-04 is tested** |

## Open before anyone may rely on this

- Voltage gradient in water around a faulted unit, and the exclusion distance it needs.
- How the duty holder would know about an unplanned diver or vessel.
- Proof-test interval for sensors that nobody can reach.
- Failure rates. None are stated because no source was found.
- Stored energy: batteries stay energised after isolation, so an isolated unit is never "safe to touch".

Related hazards: HZS-03 and HZS-06 in [subsea hazards](../subsea/hazards.csv), HZO-01 and HZO-03 in [orbital hazards](../space/hazards.csv). None has a severity yet.
