# Validation B: facility and fleet software

Epic [#65](https://github.com/CatalystPod/model/issues/65) · [Architecture](../software/index.md) · [Decision](../decisions/B.md) · [Integration tests](../automation/tests/test_integration.py)

**No package has been independently reviewed. No issue is ready to close.**

## Epic criteria

| Criterion | Evidence | Status |
|---|---|---|
| Local operations survive a partition | [B1](B1.md) trace, [B6](B6.md) dependency check, [B4](B4.md) cases 12 to 14 | Shown in models |
| Recovery preserves identities | [B2](B2.md) replacement cases, B1 epoch rules | Shown in models. No restore has been rehearsed. |
| No tenant gains a control path to the plant | No write endpoint exists; a tenant proposal is refused | The network barrier belongs to [#8](https://github.com/CatalystPod/model/issues/8) and does not exist yet |
| Every package has a reviewed disposition | [Decisions](../decisions/B.md) | Proposed only |
| Independent trace of one normal case and one failure | Both cases below, run by the author | Independent trace not done |

## Normal case

| Step | Package | Record |
|---|---|---|
| Unit enrolled and tested | B2 | Epoch 1, `IN_SERVICE` |
| Good power reading | B3 | `STORED_GOOD` |
| Fault raised | B5 | Incident `OPEN` |
| Agent suggests an inspection | G1 | `PENDING_APPROVAL` |
| Operator agrees | G1 | `HUMAN_AUTHORISED`; incident still `OPEN` |
| Work done and checked by a second person | B5 | `VERIFIED` |

## Failure case: mainboard replaced during a partition

| Attempt aimed at the old identity | Package | Outcome |
|---|---|---|
| Log in with the old credential | B2 | Refused |
| Fleet intent written before the swap | B1 | `IDENTITY_CHANGED` |
| Proposal written before the swap | G1 | `IDENTITY_CHANGED` |
| Place work while the node is held | B4 | `DEFER` |

## Interface register

| Interface | Provider | Consumer | Shared key | Checked together |
|---|---|---|---|---|
| Identity epoch | B2 | B1, B3, B5, G1, G2 | `asset_id`, `identity_epoch` | Yes |
| Installation | B2 | B3 | `installation_id` | Yes |
| Headroom | B3 | B4, G3 | circuit and loop names | No. B4 uses a fixture. |
| Capacity snapshot | B7 | B4 | `cp.capacity.snapshot/1.0` | Schema only |
| Outbox acknowledgement | B1 | B6 | receiver cursor | Same rule in both models |
| Work order reference | B5 | B2 | `work_order_id` | No. B2 does not look the order up. |

The two "No" rows are the next integration work.

## Combined risks

| Risk | Packages | Owner (role) |
|---|---|---|
| #6 or #8 assigns authority differently from PA-01 to PA-05 | All | Systems lead |
| A compromised gateway misleads placement, incidents and proposals together | B3, B4, B5, G1 | OT security lead |
| Assumed rates, limits and times are wrong | B1, B4, B6, B7 | Platform and electrical leads |
| Too few people on site for two-person rules | B1, B5, G1 | Operations lead |
| One database failure stops all site services | B6 | SRE lead |

The two-person rules add up. Epoch change, repair verification and high-risk approval each need a second person. [#41](https://github.com/CatalystPod/model/issues/41) should count them together.
