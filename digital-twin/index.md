# Digital product representation and simulation (epic #71)

Status: draft 0.1.0, 2026-12-25. Not reviewed. All data is synthetic. No result here has been compared with hardware.

**Position today:** one append-only graph answers "what was designed, what was fitted, what did it report and what did we predict" for any past moment. Readings and simulations stay separate kinds of record and cannot be exchanged.

| Package | Result | Document |
|---|---|---|
| #20 H1 | Identifier and revision model, schema, 14 rejected bad cases | [H1](H1.md) |
| #35 H2 | Interchange measured on real files; STEP is the baseline, with a checked manifest beside it | [H2](H2.md) |
| #36 H3 | Three coupled scenarios with closed forms, step study and independent solvers | [H3](H3.md) |
| #37 H4 | Nine distinct display states, read-only contract, static view | [H4](H4.md) |

## Run the checks

```bash
pip install -r firmware/requirements.txt && python3 -m unittest discover -s tests
```

```bash
python3 digital-twin/sim/coupled.py
```

```bash
python3 digital-twin/twin/render.py twin.html
```

The benches need `digital-twin/requirements.txt`, KiCad and OpenSCAD. Their recorded results are in [bench/results](bench/results).

```bash
python3 digital-twin/bench/interchange.py
```

```bash
python3 digital-twin/bench/solvers.py
```

## Main simulated finding

With all cooling lost, room air in the compact edge module may reach 30 °C in 4.4 to 6.7 seconds. Server airflow limits how much heat the metal can absorb, so the earlier 28 seconds is out of reach. See [H3](H3.md).

## Three words we keep apart

| Word | Meaning here |
|---|---|
| Estimated | Worked out by hand or taken from a listing |
| Simulated | Output of a model. Stays *uncorrelated* until a reviewed test compares it with hardware |
| Observed | Measured on a real item with a known serial and calibration |

Every `cp:tst` and `cp:sim` record must carry one of these. The checker refuses a simulation marked as observed.

## Interfaces

| With | What is exchanged | State |
|---|---|---|
| #3 requirements ledger | Pinned references such as `REQ-F2-001@1` | Format agreed in draft |
| #6 architecture | `component` (CMP-…) on positions, `interface` (IF-…) on connections | Fields exist; IDs unreviewed |
| #5, #7 safety and conformity | Part number and revision, serial, substitution approval | Lot and serial-range effectivity not modelled |
| #10, #32 trust | As-installed firmware through the `runs` edge, manifest digest | Attestation record drafted; signing and collection belong to #10 |
| #24 telemetry | Draft `cp.observation/1.0`, converted by `from_platform` | `installation_id` agreed; import of install records not built |

## Risks

| ID | Risk | Owner | State |
|---|---|---|---|
| RSK-H-001 | People update the record late, so the graph is wrong for a while | Operations | Partly controlled: "known at" queries show it; scan-to-install not designed |
| RSK-H-002 | A simulated number is quoted as performance | Every author | Controlled in data; not in slides or emails |
| RSK-H-003 | KiCad and STEP use opposite y directions; an unconverted board misses its holes by 7 mm in our fixture | H2 | Controlled by a check, if the check is run |
| RSK-H-004 | Usable battery energy falls with power, but S2 treats it as fixed | H3, #14 | Open |
| RSK-H-005 | Search-excerpt sources may be wrong or out of date | Reviewer | Open, see [sources](sources.md) |
| RSK-H-006 | Room-air time is only about 5 s, and assumes mixed air and running server fans; nothing is measured | H3, #17 | Open |
