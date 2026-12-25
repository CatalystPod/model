# Mechanical modules and transport: integration review

> Status: conceptual research, unreviewed. Not for fabrication, installation, energization or procurement. Input classes and sources are in [the input register](../../calculations/physical/data/inputs.json). Most vendor figures were read as search excerpts and still need checking against the source document.

Epic: #66. Packages: [C1](C1.md), [C2](C2.md), [C3](C3.md).

## Same-configuration check

| Gate | 40 ft high cube, 8 positions, transverse | State |
|---|---|---|
| Service envelope | 1,275 mm front, 914 mm rear, 1,032 mm passage | Passes on assumptions |
| Replacement access | Complete with a side-shifting lift | **Conditional** |
| Gross mass | Bounding case below 30,480 kg | Passes on assumptions |
| Floor load | No permitted value | **Unknown, blocks release** |
| Transport after modification | No approval route settled | **Unknown, blocks release** |

No configuration currently passes all gates.

## Traces

- **Normal case: replace a DGX unit.** #11 extraction requirement, C1 path table, C3 passage gauge, then a mock-up with a dummy mass. Evidence stops at the mock-up, which has not been built.
- **Failure case: obstructed exit.** C1 passage, C3 `egress()` rejection, then the mock-up walk test. A 300 mm obstruction leaves 732 mm and is rejected.

## Compact edge

[EDGE.md](EDGE.md) screens three 8-GPU nodes in a 20 ft high cube.

## Candidate shared envelopes

[ENVELOPES.md](ENVELOPES.md) publishes the values other sessions need.
