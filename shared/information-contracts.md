# Information shared by terrestrial, subsea and orbital assets

Revision 0.1, 2026-12-25. **Proposal.** Issues [#9](https://github.com/CatalystPod/model/issues/9), [#10](https://github.com/CatalystPod/model/issues/10), [#20](https://github.com/CatalystPod/model/issues/20), [#24](https://github.com/CatalystPod/model/issues/24), [#26](https://github.com/CatalystPod/model/issues/26) and [#32](https://github.com/CatalystPod/model/issues/32) own the schemas. This file states only what the subsea and orbital cases need from them. Where a released schema differs, the schema wins and this file changes.

**Only records are shared.** Enclosure, cooling, power, protection and qualification values are never inherited between domains. A shared asset ID does not imply a shared rating.

| Contract | Fields needed | Subsea need | Orbital need | Schema owner |
|---|---|---|---|---|
| Asset identity | Stable ID, parent assembly, configuration revision, domain, location reference, state | ID survives recovery and refurbishment. Each immersion is a new installation record | ID survives launch. Parts list frozen at integration, lot and date code kept | #10, #20 |
| Telemetry | Asset ID, name, value, unit, source time, sequence number, clock quality, gap marker, quality flag | Works through weeks of link loss | Works through hours. Late and out-of-order data accepted | #24 |
| Workload record | Job ID, input digest, model version, start, stop, energy, result state, checkpoint | Lost output is counted, not hidden | Adds discard decision, confidence and retained sample | #2, #25 |
| Firmware provenance | Component, version, digest, signer, install time, previous version, check result | No update during S2 to S7 (K4) | Rules U1 to U6 (L5) | #32 |
| Incident history | Incident ID, asset ID, times, state before and after, local action, evidence links, disposition | K4 states | L4 and L5 traces | #26 |
| Command | Command ID, issuer, counter, start, expiry, zone, result | Remote reset limits (K4) | Rules C1 to C6 (L5) | #9, #19 |

## Rules needed in all three domains

1. **Domain is mandatory.** Every asset, evidence item and requirement carries `terrestrial`, `subsea` or `orbital`. A query must not merge ratings across domains.
2. **Evidence kind is mandatory:** `estimate`, `model`, `test` or `field`. A model never becomes a test by being copied.
3. **Time carries its error.** Store source time, receive time and clock quality. Never overwrite source time.
4. **Gaps are recorded, not filled.** An interpolated value is marked as such.
5. **Replays are harmless.** Asset ID, stream, epoch and sequence number identify a record. The epoch changes when a counter restarts.
6. **Expired commands are rejected on the asset**, not only at the sender. Queued commands are discarded at link loss (terrestrial, subsea) or at the lost-link limit (orbital, L5).
7. **Safety events outrank payload data** after a gap.

## Example

```json
{
  "domain": "subsea",
  "asset_id": "example-pod-01",
  "stream": "coolant_temperature",
  "epoch": 3,
  "seq": 48213,
  "source_time": "2026-12-25T09:00:00Z",
  "clock_quality": {"synchronised": false, "error_s": 2.5},
  "value": 43.0,
  "unit": "degC",
  "evidence_kind": "model",
  "gap_before": {"from_seq": 47990, "to_seq": 48212, "reason": "link_lost"}
}
```

The names are illustrative until the owning issues release theirs.

## Differences from the draft terrestrial contracts

Session 2's drafts for #9 and #24 are unreviewed and were described to this work, not read.

| Subject | Terrestrial draft | Subsea and orbital need | State |
|---|---|---|---|
| Control from afar | No command envelope. The fleet sends desired state, and a local reconciler decides | Same for workload changes. A signed command is still needed for restart, permitted re-closing and safe-mode exit | Open. Keep it a separate contract |
| Untrusted clock | Desired state is **held** | A signed command is **rejected**. It could otherwise run late | Differs on purpose. Review |
| Clock quality | In the site snapshot, not on each message | On each record, since records arrive hours to weeks late | Proposed to #9 as a minor version |
| Store size | 14-day outbox, 30-day receiver | See below | Needs its own sizing |
| Local certificate life | Undecided | Must outlast the longest planned outage plus recovery wait | Open. A lapse must not disable local protection |

**Outage to size for.** Subsea: 45 days is the longest outage K1 prices, but cable repair can take months, so 90 days is a flagged placeholder until a site repair plan exists. Orbital: two missed passes, with 100 GB a day of payload data and 1 GB a day of health data. The lost-link limit is TBD by the operator. Event rates are not known.

## Open questions

| Question | For |
|---|---|
| Does the telemetry schema carry clock error and explicit gaps? | #24 |
| Can a record stay valid with no central contact for weeks? | #9 |
| Is the rollback floor part of the firmware record? | #32 |
| Do safeguard and zone IDs carry a domain? | #5, #8 |
