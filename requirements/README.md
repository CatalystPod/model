# Requirements ledger

Machine-readable requirements, verifications, reviews and changes. The schema is
[`schema/ledger.schema.json`](schema/ledger.schema.json); the rationale is in [A3](../architecture/A3.md).

## Add records

Put them in `ledger/<EPIC>.json` for your epic, for example `ledger/D.json`:

```json
{"schema_version": "1.0", "records": []}
```

Copy a record from [`examples/hardware-replacement.json`](examples/hardware-replacement.json), then run
`python tools/check.py`.

## Identifiers

| Kind | Format | Example | Held in |
|---|---|---|---|
| Requirement | `REQ-<PKG>-NNN` | `REQ-D1-001` | `requirements/ledger/` |
| Verification | `VER-<PKG>-NNN` | `VER-D1-001` | `requirements/ledger/` |
| Review | `REV-<PKG>-NNN` | `REV-D1-001` | `requirements/ledger/` |
| Change | `CHG-<PKG>-NNN` | `CHG-D1-001` | `requirements/ledger/` |
| Component | `CMP-<NAME>` | `CMP-CDU` | `architecture/components.json` |
| Environment | `ENV-<NAME>` | `ENV-EARTH-20` | `architecture/components.json` |
| Interface | `IF-<MEDIUM>-NN` | `IF-FLUID-01` | `architecture/interfaces.json` |
| Safety action | `SA-NN` | `SA-02` | `architecture/interfaces.json` |
| Hazard | `HZ-NN` | `HZ-01`, issued by #5 | `safety/hazards.json` (requested) |
| Risk | `RSK-<EPIC>-NNN` | `RSK-A-001` | `risk-register/` |
| Claim | `CLM-NNN` | `CLM-005` | `research/claims.json` |
| Source | `WNN`, `DNN`, `PNN` | `W03` | `research/sources.json` |

References to requirements and verifications carry a revision: `REQ-D1-001@2`. Numbers 901–999 are for synthetic examples.

## Status

`draft` → `proposed` → `accepted` → `verified`. A record can also be `held` (with a reason), `superseded` or `withdrawn`.

- **accepted**: a human from another discipline, not the author, accepted this exact revision, and the threshold is stated.
- **verified**: accepted, and a passing verification of this exact revision was itself reviewed.
- A pass must use the requirement's own method. Any failed or inconclusive test of that revision blocks `verified`.
- Dependencies must be settled first, and every source must have been opened (`access: read`).
- Safety records also need acceptance by one of the safety roles listed in `tools/ledger.py`, and a published hazard.
- A requirement may list `specialist_reviews`: electrical protection, pressure equipment, structural, machinery safety, battery or OT security. Each listed specialist
  must accept it **as well as** a safety role. Neither replaces the other. For example, an earthing requirement lists electrical protection engineering.
- Agent reviews are useful evidence but never count here.

## When a requirement changes

1. Raise `rev` and add a `change` record for that step, editorial changes included.
2. List every dependent in `impacted`. The validator computes the full set and rejects omissions.
3. Every reference to the old revision becomes an error until its owner rechecks it.
4. Old reviews and tests no longer count. To undo a decision, add a new revision with class `reversal`; never restore the old one.
