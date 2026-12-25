# Facility and fleet software

Epic B, issue [#65](https://github.com/CatalystPod/model/issues/65). Status: **draft, provisional, not independently reviewed**.

This folder specifies how a CatalystPod site keeps working when it is cut off from the fleet service, and how the two agree again afterwards. It is a set of contracts with offline reference checks. Nothing here is a deployed system.

| Package | Issue | Question it answers |
|---|---|---|
| [B1](B1.md) | [#9](https://github.com/CatalystPod/model/issues/9) | Who owns state during a partition, and how do both sides catch up? |
| [B2](B2.md) | [#10](https://github.com/CatalystPod/model/issues/10) | How does a unit get, keep and lose its identity? |
| [B3](B3.md) | [#24](https://github.com/CatalystPod/model/issues/24) | When can a reading be trusted, and does the energy add up? |
| [B4](B4.md) | [#25](https://github.com/CatalystPod/model/issues/25) | When may a job start? |
| [B5](B5.md) | [#26](https://github.com/CatalystPod/model/issues/26) | How does an alarm become finished, verified work? |
| [B6](B6.md) | [#27](https://github.com/CatalystPod/model/issues/27) | What runs the platform, and how is it rebuilt? |
| [B7](B7.md) | [#46](https://github.com/CatalystPod/model/issues/46) | Which failures take out more than one thing? |

Shared rules are in [conventions.md](conventions.md). Agreement with other packages, including **different zone numbers**, is in [alignment.md](alignment.md). Sources are in [sources.md](sources.md). Automation is in [../automation/index.md](../automation/index.md).

## Architecture

```mermaid
flowchart TB
  subgraph Z6["Z6 Fleet (external)"]
    FA[Fleet API and planning]
    FR[Engineering and operational records]
  end
  subgraph SITE["One facility"]
    subgraph Z3["Z3 Site management"]
      SY[Sync agent]
      INV[Inventory and desired state]
      INC[Alarms, incidents, work orders]
      PL[Placement]
      ADV[Advisory analysis]
      CON[Operator console]
    end
    subgraph Z5["Z5 Tenant execution"]
      WK[Compute and storage workloads]
    end
    subgraph Z4["Z4 Hardware management"]
      BMC[BMCs and read-only collector]
    end
    subgraph Z2["Z2 OT supervisory"]
      GW[Read-only telemetry gateway]
      HMI[Plant operator interface]
    end
    subgraph Z1["Z1 Controllers"]
      PLC[PLC, EMS, BMS]
    end
    subgraph Z0["Z0 Independent protection"]
      PR[Trips, relays, fire and gas]
    end
  end
  FA <-->|"intent and facts, no commands"| SY
  FR --- FA
  SY --- INV
  PL -->|start and stop jobs| WK
  BMC -->|inventory, pushed| INV
  PLC -->|status| GW
  PR -->|status contacts| GW
  BMC -->|health, pushed| INC
  GW -->|observations| INC
  GW -->|headroom| PL
  ADV -->|proposal| CON
  CON -.->|"a person acts at the plant interface"| HMI
  HMI --> PLC
```

The dashed line is a person walking to another interface. It is not a network path.

### Layers and authority

| Layer | Owns | Must keep working with the WAN down | Must never do |
|---|---|---|---|
| Fleet coordination (Z6) | Intent, cross-site planning, long-term records | No | Take over a site, issue a plant command |
| Site control plane (Z3) | Actual state, admission, incidents, audit | Yes | Write to controllers |
| Execution plane (Z5) | Running workloads and tenant data | Yes, for local data | Reach Z0 to Z4 |
| Hardware management (Z4) | Firmware, power state of IT equipment | Yes | Accept tenant or fleet logins |
| OT supervisory (Z2) | Plant view and approved setpoints | Yes | Depend on Z3 to stay safe |
| Controllers (Z1) | Control loops, local permissives | Yes | Accept commands from Z3, Z5 or Z6 |
| Protection (Z0) | Trips and latches | Yes, with no software from this repository | Be reset remotely |

### What a disconnected site can do

| Function | WAN down | Limit |
|---|---|---|
| Monitoring, alarms, incidents, work orders | Full | None |
| Operator login | Full | Site accounts and offline emergency access |
| Running workloads | Continue | Singleton workloads stop before their lease ends ([B1](B1.md)) |
| New workloads | Local data only | Work that needs the WAN waits ([B4](B4.md)) |
| Hardware replacement | Full | Serial must already be on the expected list, or a person reviews it |
| Credential rotation | Until the site CA certificate expires | Validity period is an open decision |
| New fleet intent | None | Held in the fleet outbox |
| Off-site backup | None | Local backup continues |

## Provisional assumptions

Issues [#5](https://github.com/CatalystPod/model/issues/5), [#6](https://github.com/CatalystPod/model/issues/6), [#8](https://github.com/CatalystPod/model/issues/8), [#12](https://github.com/CatalystPod/model/issues/12), [#14](https://github.com/CatalystPod/model/issues/14), [#17](https://github.com/CatalystPod/model/issues/17) and [#20](https://github.com/CatalystPod/model/issues/20) had no published output on 2026-12-25. Unreviewed drafts of some are compared in [alignment.md](alignment.md). These assumptions stand in until reviewed outputs exist. If a reviewed output disagrees, the packages listed must change.

| ID | Assumption | Waiting on | Affects |
|---|---|---|---|
| PA-01 | The site owns actual state. The fleet owns intent. | #6 | B1, B4, B6 |
| PA-02 | No fleet, tenant or agent identity has a route to Z0 or Z1. | #8 | All |
| PA-03 | Every protective function works with all of this software off. | #5, #6 | B3, B5, G1, G3 |
| PA-04 | Zone names Z0 to Z6 as drawn above. | #8 | All |
| PA-05 | A person at the site can operate the plant without this platform. | #6 | G1 |
| PA-06 | Electrical and thermal limits come from a reviewed schedule, not from nameplate values. | #12 | B4, G3 |
| PA-07 | Standby autonomy and thermal time margin are unknown, so no schedule may rely on them. | #14, #17 | G3 |
| PA-08 | Asset, installation and calibration identifiers map one to one to the product graph. | #20 | B2, B3 |

## Endpoints

| Method and path | Package | Caller scope | Changes |
|---|---|---|---|
| `GET /sites/{id}/snapshot` | B1 | `site:read` for that site | Nothing |
| `POST /sync/batches` | B1 | Site or fleet sync identity | Inbox, desired state |
| `GET /assets/{id}` | B2 | `inventory:read` | Nothing |
| `POST /enrollments` | B2 | `inventory:enroll`, Z3 or Z4 only | Registry |
| `POST /observations` | B3 | Gateway identity | Telemetry store |
| `POST /placements` | B4 | `placement:request` for that tenant | Reservations |
| `GET /sites/{id}/capacity` | B4, B7 | `capacity:read` | Nothing |
| `POST /incidents`, `POST /work-orders` | B5 | `incident:write`, `workorder:write` | Incident records |
| `POST /proposals` | G1 | `draft:proposals` | Proposal records |
| `POST /proposals/{id}/decisions` | G1 | A person, in a local session | Proposal records |
| `POST /diagnoses` | G2 | `draft:diagnoses` | Diagnosis records |
| `GET /recommendations` | G3 | `read:recommendations` | Nothing |

No endpoint writes to plant equipment.

## Study case

[study-case.md](study-case.md) repeats the placement and scheduling checks for the programme's 40 kW IT case.

## Running the checks

Python 3.11 or later and `jsonschema` 4 are needed. No network access is used.

```bash
python3 -m pip install -r software/reference/requirements.txt
```

```bash
python3 -m unittest discover -s software/tests -t software/tests
```

```bash
python3 -m unittest discover -s automation/tests -t automation/tests
```

```bash
python3 software/reference/evidence.py --check
```

The reference code tests the contracts. It is not a starting point for production services.

The [epic record](../validation/B.md) follows one normal case and one failure across the packages and lists interfaces not yet checked together. The [decision record](../decisions/B.md) gives the proposed disposition of each.
