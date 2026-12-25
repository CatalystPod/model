# Alignment with other packages

Compared on 2026-12-25 with **unreviewed drafts** described by the sessions working on [#5](https://github.com/CatalystPod/model/issues/5), [#6](https://github.com/CatalystPod/model/issues/6), [#7](https://github.com/CatalystPod/model/issues/7), [#8](https://github.com/CatalystPod/model/issues/8) and [#20](https://github.com/CatalystPod/model/issues/20). Only summaries were available, not the files. Nothing here counts as a reviewed input.

## Zone names

The #8 draft numbers zones differently. **The same number means different things**, so always say which scheme is used. These packages will move to the #8 numbers once #8 is reviewed.

| Here | #8 draft | Zone |
|---|---|---|
| Z0 | Z0 | Independent protection |
| Z1 | Z1 | Plant controllers |
| Z2 | Z2 | Site supervision |
| Z3 | Z5 | Site platform |
| Z4 | Z3 | BMCs and power units |
| Z5 | Z4 | Tenants |
| Z6 | Z8, reached through Z7 | Fleet |
| Not drawn | Z6, Z7, Z9, Z10, Z11 | Engineering workstation, DMZ, suppliers, physical security, offline vault |

## Interfaces and records

| Programme interface | Package |
|---|---|
| IF-DATA-01, IF-DATA-03 | [B7](B7.md) |
| IF-DATA-04 | [B3](B3.md) |
| IF-DATA-06 | [B1](B1.md) |
| IF-DATA-07 | [G1](../automation/G1.md) |

Requirements are in the [B](../requirements/ledger/B.json) and [G](../requirements/ledger/G.json) ledgers. Risks are in the [B](../risk-register/B.json) and [G](../risk-register/G.json) registers. A model result is recorded as analysis. Every test is still planned.

## Agreed

- The site is the only writer of actual state, and it wins conflicts.
- There is no command path from the fleet or an advisor. Protection needs no network and no general software.
- Trips are reset only at the equipment.
- Unexpired fleet intent may arrive late. The site refuses it if it is expired, stale, conflicting or for a replaced device, and accepts it only as desired state. Commands are never queued. (#6 draft, interface revision 2)
- Local work continues for 24 hours without the WAN.

## Changed here to match

| Topic | Change |
|---|---|
| Hardware management | The platform no longer opens sessions to BMCs. A collector inside that zone pushes inventory and health out. ([B3](B3.md)) |
| Site silence | Loss of contact with a site and its sensors is a critical event that needs a visit. ([B5](B5.md)) |
| Safeguard bypass | Needs its own record. Alarm suppression cannot stand in for it. ([B5](B5.md)) |
| Energy reporting | Site energy is reported per site, with pod meters below it. ([B3](B3.md)) |

## Still different

| Topic | Here | Other draft | Needs |
|---|---|---|---|
| Interface IF-CTRL-01 | No path from the site platform to plant controllers | The #6 draft lists one, `SITE-PLATFORM > FACILITY-CTRL` | #6 to define it. **Nothing here implements it.** |
| Proof of sender | Authenticated connection. The message digest is not a signature. | #8 signs each fleet request, because the connection ends in the DMZ | A signature field and key custody. This is a gap in [B1](B1.md). |
| Where approval happens | The G1 gate runs on the site platform and records agreement only | #8 has a local authorisation broker in Z2 | #8 to say whether one replaces the other |
| Where advice runs | At the site or in the fleet | #8 places AI with the fleet | #8 to confirm whether site-hosted advice is allowed |
| Long outages | Outbox sized for 14 days | #58 uses 90 days as a placeholder | Event and link rates for [#58](https://github.com/CatalystPod/model/issues/58) |
| Remote commands to unattended sites | None exist | #58 and #63 want a signed command for restart, permitted re-closing and leaving safe mode | A safety decision. The #5 draft forbids remote re-closing and reset. **B1 must not carry these commands.** |
| Clock state per message | Only in the site snapshot and in reading quality | #58 and #63 expect a flag on every record | A minor version of the message schema |
| Asset identifiers | Opaque `asset_id`, so a `cp:ser:` value fits an observation | #20 uses typed identifiers | The enrolment service to issue #20 identifiers |
