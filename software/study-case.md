# Study case: 40 kW module

[Inputs](../automation/fixtures/study-case.json) · [Model](../automation/reference/cpauto/study.py) · [Evidence](../validation/evidence/STUDY.json) · Applies to [B4](B4.md), [B7](B7.md) and [G3](../automation/G3.md)

The programme draft gives three 8-GPU nodes with one in reserve, 32.4 kW of IT peak and a 40 kW module. **Everything else here is our assumption**, including the overhead model, a 10 percent reserve and 40 kW meaning total power with cooling. Results are synthetic. They raise questions for [#12](https://github.com/CatalystPod/model/issues/12) and [#17](https://github.com/CatalystPod/model/issues/17); they do not answer them.

## Power

| Outdoor | Module power at IT peak | Nodes at full power | Nodes after keeping the reserve |
|---|---|---|---|
| 10 °C | 36.3 kW | 3 | 2 |
| 25 °C | 39.2 kW | 3 | 2 |
| 30 °C | **40.2 kW** | 2 | 2 |
| 40 °C | **42.1 kW** | 2 | 2 |

1. IT peak is over the module limit above about **29 °C** under this overhead model.
2. Two active nodes fit at every temperature tested. The third is a spare for failures, not extra capacity.
3. If the reserve node idles while powered, its draw must be counted. No figure is available.

## Placement at 25 °C

| Request | Answer |
|---|---|
| Three nodes at full power | REJECT, `SITE_TOO_SMALL` |
| Two nodes | ADMIT |
| Two nodes, one failed | ADMIT on the reserve node |
| Two nodes, two failed | DEFER |

## Scheduling

The G3 jobs and traces, with each job needing one whole node:

| Trace | Fixed priority: missed, cost | Rule-based | Predictive |
|---|---|---|---|
| Normal | 2, 106.42 | 2, 101.57 | 3, 92.51 |
| Hot | 2, 116.05 | 2, 110.76 | 3, 100.86 |
| One feed lost | 4, 90.81 | 4, 89.55 | 5, 80.49 |
| No signals | 2, 106.42 | Same, by fallback | Same, by fallback |

The dispositions in G3 do not change. In the normal and hot traces the simple rule saves about 4.6 percent with no work lost. The predictive policy saves more only by finishing fewer jobs. Its cost per unit of work is 4.8 percent lower in the normal trace, about the same as the rule.

## Storage

If storage sits on the same three nodes with three replicas, losing one leaves two nodes and **nowhere to put the third copy**. Data stays readable, but full protection returns only after a repair. The B7 capacity formula assumes a spare node beyond the replica count, so it must not be used here. A separate storage node, or an accepted repair time, is needed. The study case gives no storage or network quantities, so the rest of B7 was not rerun.
