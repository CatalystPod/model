# Engineering contribution conventions

## Package files

Each work package has three files, using the package code from the issue title (`CP-D1` → `D1`):

| File | Answers |
|---|---|
| `<area>/<PKG>.md` | What was analysed, with boundary, inputs, method, worked example and limits |
| `validation/<PKG>.md` | Each acceptance criterion, how it was checked, result and evidence gap |
| `decisions/<PKG>.md` | The decision or hold, alternatives rejected, residual risk owner, re-entry condition |

Records go in `requirements/ledger/<EPIC>.json` and risks in `risk-register/<EPIC>.json`, so two epics never
edit the same file.

## Units and boundaries

- State the boundary with every power figure: IT input, module input, or site supply.
- **kW** is real power, **kVA** apparent power, **kWh** energy. Never convert between them without
  the power factor or the duration.
- PUE is an *annual energy ratio*. Do not multiply a peak kW by PUE to size equipment.
- Redundant power supply ratings do not add to load.
- SI units, ISO dates, and a currency plus price date on every cost.

## Identifiers

Format and rules are in [`requirements/README.md`](requirements/README.md). IDs are permanent: never
reuse or renumber one. Refer to a revisioned record as `REQ-A2-001@1`.

## Review

1. Open a focused pull request from a branch. State which acceptance criteria it supports.
2. The reviewer comes from another discipline, is not the author, and reproduces the principal
   calculation or walks the example transition.
3. Record the outcome as a `review` record against the exact revision. A later revision needs a new review.
4. Safety-relevant records also need a reviewer with an independent safety role.
5. Merge first, then close the issue, and only if every acceptance criterion has reviewed evidence.
   A justified hold can be recorded without qualifying the product.

## Commits and pull requests

Imperative subject, package code first: `A5: add tariff sensitivity`. Reference the issue as `#4`.
Use "Closes" only when the closure rule above is met.
