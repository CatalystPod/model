# Integration review · Epic L

Author self-check, 2026-12-25. **Independent trace still required by #75.**

## Normal case: one day of filtered Earth observation

| Step | Record | Value |
|---|---|---|
| Collect | L1 | 300 GB raw |
| Process | L3 | 500 W at 45 % duty, inside the hot limit |
| Reject heat | L3 | 1.5 m² radiator, payload below 50 °C |
| Keep | L1 | 96 GB |
| Send | L5 | 97 GB with health data, 67 % of 144 GB |
| Accept | L1 | 96 GB useful, but **not economic** |
| Evidence | Q2, Q5 | Missing |

## Failure case: upset during an update, then two missed passes

| Step | Record | Value |
|---|---|---|
| Image corrupted while written | L4 persistent corruption | Digest check fails |
| Local action | L5 U1 | Trial never armed. Old image keeps running |
| Two passes missed | L5 | Buffer to 51 GB of 500 GB |
| Queued command expires | L5 C4 | Rejected on contact |
| Recover | L5 | Health first, reconcile, new command. Backlog clears in five passes |
| Bus effect | L2, LI-11 | None. No path from payload to bus |
| Evidence | Q2 | Missing |

## Findings between packages

| ID | Finding | Effect | Disposition |
|---|---|---|---|
| G-1 | L1 first used 75 kg while L2 allocated 96 kg | Understated cost | Fixed. A test now ties them |
| G-2 | The science case makes 1,500 GB/day raw. Compute demand is unbenchmarked | May need more than 500 W | Open. Blocks acceptance of the science ranking |
| G-3 | A polar orbit gives good passes and useful imaging, but high dose | L4 margin below 1 behind thin shielding | Open. Needs an orbit |
| G-4 | A bigger radiator raises duty, but 3 m² gets too cold with the computer off | L3 off case | Open. Rules out 3 m² with a 150 W heater |
| G-5 | L1 prices shielding inside a 5 kg enclosure | 10 mm of aluminium alone is 13.5 kg on a 0.5 m² box | Open. About $76k at launch, small against $9.5M |
| G-6 | Holding all raw data until ground confirms does not fit the 500 GB store | Discard control is weaker than first written | Limited to a sample and low-confidence data. Size the store with the mission |
| G-7 | Agent review broke the update and time rules: stale trial flag, no use of the retained image, unknown time accepted, no asset ID | Unsafe paper logic | Fixed, with a test for each. Needs the software and security reviewers |
| G-8 | L5 autonomy table contradicted the disposal timer and the latch-up retry | Unclear authority | Fixed by scope and one stated exception |
| G-9 | #5, #7 and #8 outputs are not merged | Zone and safeguard names provisional | Re-check when released |

| Acceptance criterion (#75) | State |
|---|---|
| A use case that justifies mass, power, heat, autonomy, disposal and cost together | **Not met** |
| Reviewed disposition or documented stop decision for each package | Drafted. Review missing |
| Independent trace of one normal case and one failure | Author trace only |
