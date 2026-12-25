# Validation record · Epic M

Revision 0.1, 2026-12-25 · Independent review **not started**

| Criterion from #76 | Evidence | Author result |
|---|---|---|
| Every high-consequence hazard has an owner, proof method and release hold if evidence is missing | `validation/tools/epics_check.py`: all 30 class H hazards link to an owner, a requirement and a check that exercises one of their own safeguards. CP-I4 blocks release without an approved limit | Met on paper |
| Every package has a reviewed disposition or a stop decision | Four holds with conditions. **No review yet** | Not met |
| Independent trace of one normal and one failure case | Written below for the reviewer | Not met until traced by someone else |

```bash
python3 validation/tools/epics_check.py
python3 validation/tools/ledger_export.py --check
```

The second command compares `requirements/ledger/` and `risk-register/` with the registers. These files mirror them in the format Session 1 described by message. They were not checked with its validator.

## Finding

The first cross-package run showed eight class H hazards with no requirement and no test. Each single package had passed its own check. SR-24 to SR-31 and AT-33 to AT-40 close the gap on paper.

A later read of all packages by a second AI agent found 20 more defects, among them weak battery-damage advice, a hold point placed after the tests it should control, and release rules that passed with no evidence. All are corrected and listed in the package records. It is not an independent review.

## Traces for the reviewer

| Step | Normal case: pump stops | Failure case: stolen fleet account |
|---|---|---|
| Hazard | HZ-25 | HZ-31 |
| Requirement | SR-14 | SR-03, SR-04, SR-05 |
| Safeguard | SG-28 limiter | SG-29, SG-06; local broker |
| Rule | Controller reduces load first | N08, N09, N10 are denied in `security/cases.csv` |
| Test | AT-15, AT-28 | AT-03, AT-04, AT-05 |
| Alarm | AL-06 | AL-11 |
| Return | Functional safety engineer and PIC (SC-12), after the mechanical lead records the repair | OT security, functional safety engineer and PIC; new credentials (CP-N3) |
| Evidence missing | Trip point (#17) | Test on real devices |

| Role needed | Name | Date | Result |
|---|---|---|---|
| Independent safety reviewer | | | |
| OT security reviewer | | | |
| Regulatory reviewer | | | |
