# Study case: 40 kW IT ceiling

[Inputs](../automation/fixtures/study-case.json) · [Model](../automation/reference/cpauto/study.py) · [Evidence](../validation/evidence/STUDY.json) · Applies to [B4](B4.md), [B7](B7.md) and [G3](../automation/G3.md)

**Correction.** The first version read 40 kW as total module power and reported that hot weather broke the limit. 40 kW is the ceiling for IT load. That finding was wrong and is withdrawn.

## Inputs

From Session 1's unreviewed draft: three 8-GPU nodes with one in reserve, 32.4 kW of IT peak, a 60 kW supply path, and a peak supply load of 1.54 × 35.7 = 55.0 kW. The 1.54 comes from a preliminary figure for a **larger** module in Phoenix. It leaves out battery recharge.

Our assumptions: supply load scales with IT load, one path carries everything, and placement keeps 10 percent in reserve. All results are synthetic.

## Power

| Supply path | Reserve kept | IT load that fits | Nodes at full power |
|---|---|---|---|
| 60 kW | None | 35.4 kW | 3 |
| 60 kW | 10 percent | 31.8 kW | **2** |
| 60 kW | 20 percent margin over peak | 29.5 kW | **2** |
| 66 kW | 10 percent | 35.0 kW | 3 |
| 66 kW | 20 percent margin over peak | 32.4 kW | 3, with nothing left over |

1. The IT ceiling is not the constraint. 32.4 kW is 19 percent below it.
2. **The supply path is.** At 60 kW, two serving nodes fit, but all three do not fit once a reserve is kept. That matters if supply must cover all three.
3. 66 kW is a minimum. Battery recharge would need more.

## Placement

| Request | 60 kW path | 66 kW path |
|---|---|---|
| Three nodes at full power | REJECT, `SITE_TOO_SMALL` | ADMIT |
| Two nodes | ADMIT | Not run |
| Two nodes, one failed | ADMIT on the reserve node | Not run |
| Two nodes, two failed | DEFER | Not run |

This run exposed a fault in the B4 model. It answered DEFER to the first request, because it treated permanent base load as work that would finish. The snapshot now carries `base_w`, and the answer is REJECT.

## Scheduling at 60 kW

The G3 jobs, with each job needing one whole node:

| Signals | Fixed priority: missed, cost | Rule-based | Predictive |
|---|---|---|---|
| Present | 2, 153.25 | 2, 146.32 | 3, 131.78 |
| Missing | 2, 153.25 | Same, by fallback | Same, by fallback |

The G3 dispositions do not change. The simple rule saves 4.5 percent with no work lost. The predictive policy costs 5.8 percent less per unit of work but finishes one job fewer.

The overhead is a fixed worst-case figure and one path carries the full load, so this case cannot show the effect of weather or of losing a feed.

## Storage

With three replicas on the same three nodes, losing one leaves two and **nowhere to put the third copy**. The B7 capacity formula assumes a spare node beyond the replica count, so it must not be used here.

| Option | After losing one node | Problem |
|---|---|---|
| **A. Separate fourth storage node** | Rebuilds by itself | More hardware, power and cost, none of it priced |
| B. Maximum repair time | Two copies until someone replaces the node | Fails if parts or people cannot reach the site in time |

**Proposed: A.** Healing should not depend on access to the site, and a compute repair should not put data at risk. The IT ceiling leaves 7.6 kW, but the supply path needs checking first. If A is refused, use B with a limit set by [#41](https://github.com/CatalystPod/model/issues/41) and an off-site copy of anything that cannot be recreated.

The study case gives no storage or network quantities, so the rest of B7 was not rerun.
