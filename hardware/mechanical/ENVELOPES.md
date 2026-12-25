# Candidate engineering envelopes for other sessions

> Status: conceptual research, unreviewed. Not for fabrication, installation, energization or procurement. Input classes and sources are in [the input register](../../calculations/physical/data/inputs.json). Most vendor figures were read as search excerpts and still need checking against the source document.

Machine-readable copy: `calculations/physical/outputs/envelopes.json`. All values are **candidates**. They have not had the independent review the issues require, so use them for screening and record the revision you used.

<!-- table:env -->
| ID | Base | Low | High | Unit and boundary | Basis | Issue | Hold |
|---|---|---|---|---|---|---|---|
| ENV-RACK-WIDTH | 600.0 | 600.0 | 800.0 | mm | manufacturer excerpt | #11 | verify submittal drawing |
| ENV-RACK-DEPTH | 1,115.0 | 1,100.0 | 1,200.0 | mm | manufacturer excerpt | #11 | verify submittal drawing |
| ENV-RACK-HEIGHT | 1,998.0 | 1,998.0 | 2,000.0 | mm | manufacturer excerpt | #11 | verify submittal drawing |
| ENV-RACKS-40HC | 8.0 | 0.0 | 8.0 | racks | calculated | #11 | side-shift lift, egress and containment reviews |
| ENV-RACKS-20HC | 2.0 | 0.0 | 2.0 | racks | calculated | #11 | as 40HC; box dimensions partly assumed |
| ENV-PURPOSE-WIDTH | 3,423.7 |  |  | mm inside | calculated | #11 | road permit or split module |
| ENV-SERVICE-FRONT | 1,274.7 | 914.0 | 1,450.0 | mm | calculated | #11 | lift selection and local code |
| ENV-SERVICE-REAR | 914.0 | 762.0 | 1,219.0 | mm | assumption | #11 | local code |
| ENV-RACK-MASS | 1,021.0 |  | 1,361.0 | kg loaded rack | manufacturer excerpt | #28 | floor capacity unknown |
| ENV-RACK-MASS-ACCEL | 1,887.0 | 1,471.9 | 1,887.0 | kg | manufacturer excerpt | #28 | two listings disagree |
| ENV-IT-PEAK-CPU | 95.4 | 74.1 | 167.4 | kW at rack input | calculated | #12 | workload from #2 and measured traces |
| ENV-IT-AVG-CPU | 72.9 | 37.3 | 97.8 | kW at rack input | calculated | #12 | workload from #2 |
| ENV-SITE-PEAK-CPU | 155.5 | 147.6 |  | kW at utility meter, dry rejection, Phoenix base, Chicago low | calculated | #13 | supplier curves; excludes battery recharge |
| ENV-PUE-CPU | 1.28 | 1.13 | 1.43 | annual ratio, screened-in methods, constant peak load | calculated | #16 | supplier curves and part-load data |
| ENV-IT-PEAK-GPU-AIR | 93.8 | 91.7 | 108.6 | kW at rack input | calculated | #12 | workload from #2 and measured traces |
| ENV-IT-AVG-GPU-AIR | 91.0 | 46.5 | 94.4 | kW at rack input | calculated | #12 | workload from #2 |
| ENV-SITE-PEAK-GPU-AIR | 144.0 | 136.7 |  | kW at utility meter, dry rejection, Phoenix base, Chicago low | calculated | #13 | supplier curves; excludes battery recharge |
| ENV-PUE-GPU-AIR | 1.28 | 1.13 | 1.43 | annual ratio, screened-in methods, constant peak load | calculated | #16 | supplier curves and part-load data |
| ENV-IT-PEAK-GPU-LIQUID | 144.2 | 130.1 | 150.2 | kW at rack input | calculated | #12 | workload from #2 and measured traces |
| ENV-IT-AVG-GPU-LIQUID | 141.4 | 95.7 | 144.8 | kW at rack input | calculated | #12 | workload from #2 |
| ENV-SITE-PEAK-GPU-LIQUID | 201.7 | 186.3 |  | kW at utility meter, dry rejection, Phoenix base, Chicago low | calculated | #13 | supplier curves; excludes battery recharge |
| ENV-PUE-GPU-LIQUID | 1.18 | 1.15 | 1.21 | annual ratio, screened-in methods, constant peak load | calculated | #16 | supplier curves and part-load data |
| ENV-HEAT-SINK-CPU | 150.7 |  |  | kW rejected | calculated | #16 | supplier curves |
| ENV-HEAT-SINK-GPU-AIR | 139.5 |  | 152.6 | kW rejected | calculated | #16 | supplier curves |
| ENV-HEAT-SINK-GPU-LIQUID | 195.4 |  |  | kW rejected | calculated | #16 | supplier curves |
| ENV-LIQUID-SUPPLY | 40.0 | 32.0 | 45.0 | C at rack | rack vendor excerpt | #30 | OEM coolant and temperature approval |
| ENV-LIQUID-FLOW-ACCEL | 130.0 | 120.0 | 130.0 | L/min per rack | rack vendor excerpt | #30 | OEM confirmation |
| ENV-AIR-INLET | 24.0 | 18.0 | 27.0 | C | secondary source | #16 | ASHRAE primary text |
| ENV-AC-SUPPLY | 400.0 | 380.0 | 415.0 | V three phase | assumption | #13 | site jurisdiction |
<!-- /table -->

## How to use them

- **Session 1, product selection (#22):** treat rack positions, purpose-built width and peak load as vetoes, not targets. Low values of zero rack positions mean the layout fails if its hold is not cleared.
- **Session 2, workload admission (#2, #25, #54):** admit against peak kW at the rack input. Use average kW only for energy. Accelerator power is synchronous, so apply no diversity to it.
- **Session 4, electronics and digital twin (#18, #20, #31):** use the meter points M1 to M8 in [D2](../../power/D2.md) and the sensor list in [E3](../../cooling/E3.md).

These are larger reference modules. The compact edge module (32.4 kW IT) is screened separately in [EDGE](EDGE.md). For container layouts, propose a rack width of 600 mm: 800 mm racks leave too little exit passage.

## Network and power interfaces

| Interface | Candidate | Hold |
|---|---|---|
| Rack power | Three-phase 400 V class, dual feed where the topology allows | Jurisdiction, connector and rating |
| Rack DC | 48 V class busbar as an alternative | OCP frame and shelf data |
| Network | Allow 2U and up to about 2.1 kW per fully populated optical switch | Switch maximum power not retrieved |
| Operations network | Separate entry plate and trays from tenant data | Session 4 trust zones, #8 |
