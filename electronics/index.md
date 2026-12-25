# Electronics and firmware (epic #69)

Status: draft 0.1.0, 2026-12-25. Not reviewed. Planning only.

**Position today:** buy every item that can hurt someone or stop the site. One custom board, a sensor aggregation board, is a candidate, and it is on hold until a bought alternative has been measured and shown to miss the limit.

| Package | Result | Document |
|---|---|---|
| #18 F1 | 12 module categories: 10 buy, 1 integrate, 1 custom on hold | [F1](F1.md) |
| #31 F2 | Three signal chains; ordinary RTDs cannot support a useful heat balance at a 5 K rise | [F2](F2.md) |
| #32 F3 | A/B update with trial boot; 1,118 simulated power-cut cases | [F3](F3.md) |
| #33 F4 | Release rules for a board and its fixtures | [F4](F4.md) |
| #47 F5 | 14 transitions, checked over every reachable state; remote requests disabled | [F5](F5.md) |

## Run the checks

```bash
pip install -r firmware/requirements.txt && python3 -m unittest discover -s tests
```

`tests/test_electronics.py` alone needs only the standard library. `tests/test_epic_traces.py` follows one normal case and one failure across the packages.

## Rules that apply to every package

- Numbers are engineering estimates, listed data or simulation. No hardware has been measured.
- Named products are examples from public listings, not selections or endorsements.
- Site and safety authority stays with qualified people. The author of a document cannot approve it.
- Sources and how far each was checked: [sources.md](sources.md).

## Inputs still open

| Input | Assumed until then | Effect if different |
|---|---|---|
| #5 safeguards | Every trip is a separate, bought, hard-wired device | F5 transitions T11 and T12, F1-12 |
| #6 interfaces | Controllers act locally; site software only advises | F1, F5 |
| #8 trust zones | Gateway sits between OT and site platform, outbound only | F2, F3 |
| #12, #13 loads and topology | 48 V nominal rack bus, 24 V DC controls | F1-01 to F1-03 |
| #14 autonomy | IT load never restarts alone; cooling only under conditions | F5, after a power cut |
| #17 thermal transient | A fixed fallback setting exists and is safe for a stated time | F5 state FALLBACK |
| #19 command approval | A proposal reaches a person, never a controller | F5 |

## Module sizes

Two draft sizes are in use, neither reviewed. Every load figure must name its module.

| Module | IT load | Used here for |
|---|---|---|
| Compact edge, three nodes | 32.4 kW, 40 kW limit | Baseline: F1, F2 example, H3 scenarios |
| Larger reference module | 94 to 144 kW peak | Coolant temperatures in F2, room-air transient in F5 and H3 |

## Interfaces

IDs come from the draft architecture (#6) and are unreviewed there too.

| Interface | Between | This epic's position | Open |
|---|---|---|---|
| IF-DATA-05 | Facility controller to telemetry gateway | Read only. Fields in [F2](F2.md#gateway-mapping) | Point list from the selected controller |
| IF-CTRL-01 | Site platform to facility controller | Reserved and disabled. If enabled: a named person on site only, and the controller may refuse. [F5](F5.md#approved-requests-if-ctrl-01) | Setpoint limits, #19 message format |
| IF-SAFE-01 | Emergency switch to power distribution | Hard-wired, opens on loss of signal | Device, response time |
| IF-SAFE-02 | Leak trip to cooling unit | Hard-wired. Must remove the heat load before stopping a pump | Cause-and-effect matrix, response time |
| IF-SAFE-05 | Battery trip to UPS | Vendor's certified battery system | Vendor evidence |
| IF-SAFE-07 | Thermal limiter to power distribution | Hard-wired, opens on loss of signal | Setting, response time |

## Risks

| ID | Risk | Owner | State |
|---|---|---|---|
| RSK-F-001 | Cooling may stay off after a power cut with nobody on site | #14, #17, #5 | Rule proposed, decision needed |
| RSK-F-002 | MCUboot documents no key revocation | F3 | Open, needs a provisioning design |
| RSK-F-003 | Gateway example is listed to 50 °C only and shows no isolated serial port | F1 | Open, needs ambient data |
| RSK-F-004 | OPC UA support on the example PLC is unclear | F1 | Open, ask vendor by order number |
| RSK-F-005 | Zephyr 3.7 LTS maintenance statements conflict (January 2027 or about five years) | F3 | Open, do not start on 3.7 |
| RSK-F-006 | If sold in the EU, CRA vulnerability reporting already applies | #7 | Open, legal owner needed |
