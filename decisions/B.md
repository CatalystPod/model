# Decision B: facility and fleet software

Epic [#65](https://github.com/CatalystPod/model/issues/65) · [Architecture](../software/index.md) · [Validation](../validation/B.md)

**Status: proposed.** Nothing here is accepted until the package reviews are complete.

## Dispositions

| Package | Proposed disposition | Blocked by |
|---|---|---|
| [B1](B1.md) | Adopt the protocol as the draft contract | #6, #8, event rates from #12, review |
| [B2](B2.md) | Adopt the identity model as the draft contract | #6, #8, #20 alignment, review |
| [B3](B3.md) | Adopt observation and energy rules as draft | #12 meter boundaries, review |
| [B4](B4.md) | Adopt the admission check as draft; limits are placeholders | #12, review |
| [B5](B5.md) | Adopt the workflow as draft; times are placeholders | #41, review |
| [B6](B6.md) | Podman at the edge, K3s for larger sites; **hold** any DCIM purchase | #8, vendor terms, restore rehearsal, review |
| [B7](B7.md) | Adopt the method; no topology is approved | #8, site survey, review |

## Decisions that apply across packages

1. The site runs without the fleet. The fleet does not run the site.
2. Commands never travel between fleet and site.
3. Identity belongs to a unit and changes with its boards.
4. Unknown is a valid answer everywhere: in energy, headroom, alarms and diagnosis. It never becomes zero, clear or available.
5. PostgreSQL holds the record. Brokers, caches and dashboards can be lost.

## Rejected at programme level

| Alternative | Why not |
|---|---|
| Central control plane with thin sites | A WAN cut would stop operation. |
| Fully independent sites | No common inventory, planning or release control. |
| One DCIM product as the whole platform | No offline or export evidence was found, and none was shown to cover placement, sync and trust. |

## Dissent

None recorded, because nobody else has reviewed this. The most debatable choices are manual failover at the edge, closed schemas, and withholding a ratio when one meter is missing.
