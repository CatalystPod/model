# Cooling and water systems: integration review

> Status: conceptual research, unreviewed. Not for fabrication, installation, energization or procurement. Input classes and sources are in [the input register](../calculations/physical/data/inputs.json). Most vendor figures were read as search excerpts and still need checking against the source document.

Epic: #68. Packages: [E1](E1.md), [E2](E2.md), [E3](E3.md), [E4](E4.md).

## Closed heat balance

The same TMY3 weather files are used for rejection, water, heat reuse and solar yield. E1 follows heat from the rack input to the final sink, and each ledger is tested for closure.

| Check | CPU, contained air | Air-cooled GPU, rear door | Liquid-cooled GPU |
|---|---|---|---|
| Residual room heat bounded | Yes | Yes, all heat passes through room air first | Yes, about 32 kW |
| Water bounded | Dry: none. Wet: upper bound | Same | Same |
| Rejection bounded at zero offtake | Yes | Yes | Yes |
| Failure time known | **No, screened only** | **No, screened only** | **No, screened only** |

The epic condition is not met until failure time is supported by OEM limits and test data.

## Traces

- **Normal case, hot day in Phoenix:** D1 peak, E1 boundary table, trim compressor, utility peak in the shared envelopes. Evidence stops at supplier capacity curves.
- **Failure case, loss of external rejection:** E3 transient, D3 protected fans and pumps, workload throttle, independent trip. Evidence stops at the OEM limit and shutdown time.
