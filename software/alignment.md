# Alignment with other packages

Compared on 2026-12-25 with **unreviewed drafts** described by the sessions working on [#5](https://github.com/CatalystPod/model/issues/5), [#6](https://github.com/CatalystPod/model/issues/6), [#7](https://github.com/CatalystPod/model/issues/7), [#8](https://github.com/CatalystPod/model/issues/8) and [#20](https://github.com/CatalystPod/model/issues/20). The drafts in [#79](https://github.com/CatalystPod/model/pull/79), [#81](https://github.com/CatalystPod/model/pull/81), [#87](https://github.com/CatalystPod/model/pull/87) and [#90](https://github.com/CatalystPod/model/pull/90) were then read in full. The others are known here only from summaries. Nothing here counts as a reviewed input.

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
| IF-CTRL-01 | None. Revision 2 (draft) is reserved, disabled and carries nothing. Enabling it needs a reviewed decision in #6, #8 and #47. |

Requirements are in the [B](../requirements/ledger/B.json) and [G](../requirements/ledger/G.json) ledgers. Risks are in the [B](../risk-register/B.json) and [G](../risk-register/G.json) registers. A model result is recorded as analysis. Every test is still planned.

## Agreed

- The site is the only writer of actual state, and it wins conflicts.
- There is no command path from the fleet or an advisor. Protection needs no network and no general software.
- Trips are reset only at the equipment.
- Unexpired fleet intent may arrive late. The site refuses it if it is expired, stale, conflicting or for a replaced device, and accepts it only as desired state. Commands are never queued. (#6 draft, interface revision 2)
- The G1 gate records agreement. The Z2 broker is separate and does not accept that record as proof.
- Advice may run on the site platform with telemetry only. It has no path to request plant action.
- Controllers own their command epoch. A G1 proposal quotes it and is refused if it has moved. (#47 draft)
- Local work continues for 24 hours without the WAN.

## Changed here to match

| Topic | Change |
|---|---|
| Hardware management | The platform no longer opens sessions to BMCs. A collector inside that zone pushes inventory and health out. ([B3](B3.md)) |
| Site silence | Loss of contact with a site and its sensors is a critical event that needs a visit. ([B5](B5.md)) |
| Life-safety alarms | A one-minute class, SEV0, and a longer list that can never be suppressed. ([B5](B5.md)) |
| Restore | Intent written before a restore needs a new approval. ([B1](B1.md)) |
| Local session | Defined as physically on site. ([G1](../automation/G1.md)) |
| Safeguard bypass | Needs its own record. Alarm suppression cannot stand in for it. ([B5](B5.md)) |
| Energy reporting | Site energy is reported per site, with pod meters below it. ([B3](B3.md)) |

## Still different

| Topic | Here | Other draft | Needs |
|---|---|---|---|
| **AI path to the plant** | None. An agent's proposal ends as a record. | [#81](https://github.com/CatalystPod/model/pull/81) lets `fleet-service` in Z8, the zone that holds the AI agents, request less load (C10). The DMZ forwards it (C11), and the broker may pass it to the controller with nobody on site (C18). No conduit requires a person to have made or accepted it. | #8 to require a named person as the origin of anything the broker passes to Z1, or to exclude `fleet-service`. Load reduction is the safe direction, but it is still an effect that no person chose. |
| **Route for site and fleet sync** | B1 runs between the site platform and the fleet | [#81](https://github.com/CatalystPod/model/pull/81) has no conduit for it. Only signed images may go from the DMZ to the platform, and nothing may leave it. | #8 to add two: site facts outward, and signed fleet intent inward. Until then **B1 has no permitted route**, and an agent in the fleet cannot reach the G1 gate. |
| Proof of sender | Authenticated connection. The message digest is not a signature. | #8 signs each fleet request, because the connection ends in the DMZ | Algorithm and key lifetimes from the security owner. This is a gap in [B1](B1.md). |
| Long outages | Outbox sized for 14 days | #58 uses 90 days as a placeholder | Event and link rates for [#58](https://github.com/CatalystPod/model/issues/58) |
| Remote commands to unattended sites | None exist | #58 and #63 want a signed command for restart, permitted re-closing and leaving safe mode | A safety decision. The #5 draft forbids remote re-closing and reset. **B1 must not carry these commands.** |
| Clock state per message | Only in the site snapshot and in reading quality | #58 and #63 expect a flag on every record | A minor version of the message schema |
| Asset identifiers | Opaque `asset_id`, so a `cp:ser:` value fits an observation | #20 uses typed identifiers | The enrolment service to issue #20 identifiers |
