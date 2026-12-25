# Compact edge screen: three 8-GPU nodes in a 20 ft high cube

> Status: conceptual research, unreviewed. Not for fabrication, installation, energization or procurement. Input classes and sources are in [the input register](../../calculations/physical/data/inputs.json). Most vendor figures were read as search excerpts and still need checking against the source document.

Supports #11, #17, #22, #28, #48 and #50. This is the study case from the Session 1 draft: 32.4 kW IT, 35.7 kW heat, 40 kW limit. It is **not** one of the larger reference modules in [D1](../../power/D1.md), whose peaks are 94 to 144 kW. Do not mix the two sets of figures.

## Result

- Three nodes in two racks fit on assumed clearances, **with 600 mm racks only**. Racks 800 mm wide leave too little exit passage.
- The 20 ft high cube dimensions are partly assumed, because no carrier sheet for that box was retrieved.
- **If all cooling stops while the server fans run, mixed air reaches 30 C in about 6 s.** The 28 s best case assumes equipment absorbs heat instantly and must not be used for a trip.

## Space

<!-- table:edge_space -->
| Rack width, mm | Check | Need, mm | Have, mm | Margin, mm |
|---|---|---|---|---|
| 600 | length: rear + rack + front | 3,226.1 | 4275 | 1,048.9 |
| 600 | side passage for egress | 762 | 1032 | 270 |
| 600 | shift node sideways into passage | 582.6 | 1032 | 449.4 |
| 800 | length: rear + rack + front | 3,226.1 | 4275 | 1,048.9 |
| 800 | side passage for egress | 762 | 632 | -130 |
| 800 | shift node sideways into passage | 582.6 | 632 | 49.4 |
<!-- /table -->

Front clearance here follows the node depth (897 mm plus 300 mm handling), because this module has no deep storage unit. The passage is too narrow to turn a node, so a side-shifting lift is needed, as in [C1](C1.md). There is one exit. That needs written agreement from the fire authority or its accepted engineer, or a second exit.

Space for power and cooling is the 1.5 m end zone, a gross 7.5 m3, plus 1049 mm of unused length. The entry path must come out of that space. Whether a real cooling unit and switchboard fit is **not shown**: no equipment has been selected.

## Mass

<!-- table:edge_mass -->
| Item | Mass, kg | Basis |
|---|---|---|
| shell | 2400 | assumption |
| two racks, three nodes | 764.8 | manufacturer, plus assumed accessories |
| lining, trays, containment | 1,750.0 | assumption |
| power and cooling plant, no batteries | 1,750.0 | assumption |
| **total (range)** | 6,665 (5,015 to 8,965) | calculated |
<!-- /table -->

The heavier rack holds two nodes and weighs 448 kg, below its 1,021 kg dynamic rating. Permitted floor point load is unknown.

## Total loss of cooling

From 24 C supply air to the 30 C DGX H100/H200 inlet maximum.

<!-- table:edge_loss -->
| Module heat, kW | One pass of room air, s | Air alone to 30 C, s | **Airflow-limited to 30 C, s** | Instant absorption to 30 C (best case), s |
|---|---|---|---|---|
| 30.6 | 10.2 | 5.4 | 7.4 | 32.3 |
| 35.7 | 8.7 | 4.6 | 6.4 | 27.7 |
| 40.0 | 7.8 | 4.1 | 5.7 | 24.7 |
<!-- /table -->

- **One pass** is the time for the servers to draw the whole room volume through once. After that, air already heated by about 11 K is back at the inlets unless containment holds. Less air on the cold side means less time.
- **Air alone** ignores all equipment mass.
- **Airflow-limited** lets 30% of equipment mass absorb heat, but no faster than the airflow can carry it. Use this column. The method is in [E3](../../cooling/E3.md).
- **Instant absorption** is a best case only.

## Uninterrupted cooling supply

Input to draft interface IF-ELEC-06 and draft requirement SR-37 (cooling keeps running through every supply transfer, or IT load is removed automatically before a limit).

<!-- table:edge_supply -->
| Load that must stay powered | Base, kW | Range, kW |
|---|---|---|
| room fans | 2.7 | 1.1 to 6.8 |
| coolant pumps | 0.5 | 0.3 to 1.1 |
| **total** | 3.2 | 1.4 to 7.9 |
<!-- /table -->

Fan pressure, fan efficiency and pump share are all assumptions. Server fans are already in the IT load. Compressors and outdoor rejection fans are excluded.

<!-- table:edge_ride -->
| Case | Seconds | Fan and pump energy, kWh | Stored cooling at 6 K rise, L |
|---|---|---|---|
| generator starts first time | 20 | 0.02 | 30 |
| one refused start or transfer | 80 | 0.07 | 120 |
| no generator, orderly IT shutdown on battery | 180 | 0.16 | 271 |
<!-- /table -->

- **Running fans and pumps is not enough.** They only move heat. Something must absorb it until heat rejection returns, which is the stored-cooling column. If there is none, IT load must drop at once.
- The times run only to restored power. **Compressor or dry-cooler restart time comes on top and is unknown.** Each extra minute needs about 90 L more stored cooling.
- Generator times are planning assumptions. The shutdown time is an assumption too.
- Energy is small, so the source is sized by power, transfer time and reliability.
- If no lithium-ion battery is allowed, another ride-through source is needed, or IT load must drop at the outage. This links to the battery hold in [D3](../../power/D3.md).
- A liquid-cooled variant needs the same protection for the coolant distribution unit pumps.

## Stored water and battery in the layout

<!-- table:edge_add -->
| Item | Value |
|---|---|
| Plant space after a 762 mm exit path, m3 | 8.4 |
| Stored water, L | 271 |
| Tank installed volume, m3 | 0.54 |
| Space left for all power and cooling plant, m3 | 7.9 |
| Tank and water mass, kg | 383 |
| Module mass with full tank, kg | 7,048 |
| Battery-backed load, kW | 38.6 |
| Energy for 180 s, kWh | 1.9 |
| Battery cabinets of the D3 class, including one spare | 2 |
<!-- /table -->

- **The water tank fits by volume and adds little mass.** Tank shape, floor load, leak containment and pipework are not designed. Tank factors are assumptions.
- **The battery is not placed inside.** The draft hazard work holds lithium-ion batteries out of the IT volume, so it needs a separate vented compartment outside this box. Cabinet dimensions and mass were not retrieved, so that compartment's size and mass are **unknown** and are not in the totals above.
- Two cabinets of that class far exceed the energy needed. A smaller product would suit this module better.
- Whether the power and cooling plant fits in the space left is still **not shown**.

## What this does not settle

Node choice, real cooling equipment, measured containment leakage, server fan response to rising inlet temperature, and floor capacity.
