== #5
[P0] [CP-M1] Inventory hazardous energy and allocate independent safeguards
**Epic M · Safety, cybersecurity and regulatory evidence**  |  P0  |  CP-M1 · Inventory hazardous energy and allocate independent safeguards
## Objective and rationale
Identify who can prevent harm when control, communications or personnel fail. Software alarms alone provide insufficient evidence.
## Dependencies and scope
Ready for research from the programme brief. No predecessor issue.
## Technical approach and deliverables
1. Inventory applicable sources, versions and missing inputs. Agree the measurement boundary and failure cases with the reviewer.
2. Draft preliminary hazard analysis covering shock, arc, battery propagation, fire, pressure, hot fluids, lifting, robotics, unauthorized entry and service isolation. Map initiating events to barriers, manual authority, diagnostics and proof-test owners.
3. Deliver the analysis, worked examples, decision rationale and a verification matrix with expected outcomes and evidence gaps.
Proposed paths in `CatalystPod/model` · `safety/M1.md`, `validation/M1.md` and `decisions/M1.md`. These are future documentation locations. No repository initialization or implementation in this assignment.
## Acceptance and verification
- [ ] Each hazard has severity, exposure, residual risk, reviewer and stop condition.
- [ ] A fault tree for concurrent network and sensor loss must identify common causes and an independent means of protection.
Independent verification — A second discipline reviewer reproduces the principal calculation or walks the example transitions against the cited evidence. Record discrepancies, limitations and the disposition of each check. Keep estimates, models and physical observations distinct.
## Ownership, safety and completion
- Required disciplines — independent safety, OT security, regulatory and domain specialists.
- Complexity — M · 3–5 engineering days. Assumes desk research, available documentation and one review cycle. Excludes procurement, lab and approval lead times.
- Safety and security — Planning only. Use redacted evidence, least privilege and independent local safeguards. No equipment operation, live changes, purchasing or deployment. Qualified humans own safety decisions. Authors and agents cannot approve their own work.
- Done when a versioned evidence package, requirement links, review result, unresolved risks with owners and decision or justified hold are recorded. A hold does not qualify a product.
## Sources to check
- [W30 · Safety and functional safety](https://www.iec.ch/functional-safety)
- [W11 · NFPA 855 Standard Development](https://www.nfpa.org/codes-and-standards/nfpa/855)
- [W55 · IEC 60204-1:2016+AMD1:2021 CSV | IEC](https://webstore.iec.ch/en/publication/71256)
- Internal Drive register — D03, D05, D13 (controlled references in the CatalystPod engineering report). Treat prior proposals as inputs to verify. Keep private links and raw material out of public issues.
== #7
[P0] [CP-M2] Map site and product obligations to evidence and signatories
**Epic M · Safety, cybersecurity and regulatory evidence**  |  P0  |  CP-M2 · Map site and product obligations to evidence and signatories
## Objective and rationale
Determine what approvals could constrain the design before freezing an enclosure. Site and customer jurisdictions remain open.
## Dependencies and scope
Use the reviewed outputs below as input baselines. Record their revisions. Drafts may use flagged assumptions, but acceptance depends on resolving these inputs.
- #5 — Inventory hazardous energy and allocate independent safeguards
## Technical approach and deliverables
1. Inventory applicable sources, versions and missing inputs. Agree the measurement boundary and failure cases with the reviewer.
2. Separate product placement, building, worker, utility, fire, pressure, refrigerant, water, emissions and data obligations. Compare an EU candidate and a non-EU case. Record authority, edition, trigger, applicability rationale and evidence owner.
3. Deliver the analysis, worked examples, decision rationale and a verification matrix with expected outcomes and evidence gaps.
Proposed paths in `CatalystPod/model` · `safety/M2.md`, `validation/M2.md` and `decisions/M2.md`. These are future documentation locations. No repository initialization or implementation in this assignment.
## Acceptance and verification
- [ ] Two jurisdiction matrices distinguish legal duties from voluntary or contractual references.
- [ ] Flag unresolved site, export and professional sign-off questions as blocking release.
- [ ] No generic compliance badge.
Independent verification — A second discipline reviewer reproduces the principal calculation or walks the example transitions against the cited evidence. Record discrepancies, limitations and the disposition of each check. Keep estimates, models and physical observations distinct.
## Ownership, safety and completion
- Required disciplines — independent safety, OT security, regulatory and domain specialists.
- Complexity — M · 3–5 engineering days. Assumes desk research, available documentation and one review cycle. Excludes procurement, lab and approval lead times.
- Safety and security — Planning only. Use redacted evidence, least privilege and independent local safeguards. No equipment operation, live changes, purchasing or deployment. Qualified humans own safety decisions. Authors and agents cannot approve their own work.
- Done when a versioned evidence package, requirement links, review result, unresolved risks with owners and decision or justified hold are recorded. A hold does not qualify a product.
## Sources to check
- [W24 · ISO/IEC 22237-1 data centre facilities](https://www.iso.org/standard/78550.html)
- [W12 · IEC 60364-1:2025 | IEC](https://webstore.iec.ch/en/publication/63699)
- [W25 · EU 2024/1364 data centre reporting scheme](https://eur-lex.europa.eu/legal-content/en/ALL/?qid=1773007012865&uri=CELEX%3A32024R1364)
- [W74 · NFPA 75 Standard Development](https://www.nfpa.org/codes-and-standards/7/5/nfpa-75)
- Internal Drive register — D03, D05, D13 (controlled references in the CatalystPod engineering report). Treat prior proposals as inputs to verify. Keep private links and raw material out of public issues.
== #8
[P0] [CP-M3] Divide tenant, management, OT and safety trust zones
**Epic M · Safety, cybersecurity and regulatory evidence**  |  P0  |  CP-M3 · Divide tenant, management, OT and safety trust zones
## Objective and rationale
Prevent a compromised workload or central account from gaining plant authority. Maintenance access introduces separate paths.
## Dependencies and scope
Use the reviewed outputs below as input baselines. Record their revisions. Drafts may use flagged assumptions, but acceptance depends on resolving these inputs.
- #5 — Inventory hazardous energy and allocate independent safeguards
- #3 — Design the requirements ledger and independent review process
## Technical approach and deliverables
1. Inventory applicable sources, versions and missing inputs. Agree the measurement boundary and failure cases with the reviewer.
2. Draw conduits for physical access, BMC, telemetry, vendors, engineering workstations, tenant fabric, credentials and backups. Specify least privilege, time-bound access, authenticated encryption, key custody, revocation and offline emergency access.
3. Deliver the analysis, worked examples, decision rationale and a verification matrix with expected outcomes and evidence gaps.
Proposed paths in `CatalystPod/model` · `safety/M3.md`, `validation/M3.md` and `decisions/M3.md`. These are future documentation locations. No repository initialization or implementation in this assignment.
## Acceptance and verification
- [ ] The access matrix denies tenant-to-controller, stale vendor and cross-site requests.
- [ ] Review a lost credential and WAN partition with local staff.
- [ ] Identify evidence for every permitted conduit.
Independent verification — A second discipline reviewer reproduces the principal calculation or walks the example transitions against the cited evidence. Record discrepancies, limitations and the disposition of each check. Keep estimates, models and physical observations distinct.
## Ownership, safety and completion
- Required disciplines — independent safety, OT security, regulatory and domain specialists.
- Complexity — M · 3–5 engineering days. Assumes desk research, available documentation and one review cycle. Excludes procurement, lab and approval lead times.
- Safety and security — Planning only. Use redacted evidence, least privilege and independent local safeguards. No equipment operation, live changes, purchasing or deployment. Qualified humans own safety decisions. Authors and agents cannot approve their own work.
- Done when a versioned evidence package, requirement links, review result, unresolved risks with owners and decision or justified hold are recorded. A hold does not qualify a product.
## Sources to check
- [W01 · Guide to Operational Technology (OT) Security](https://csrc.nist.gov/pubs/sp/800/82/r3/final)
- [W54 · IEC 62443-3-2:2020 | IEC](https://webstore.iec.ch/en/publication/30727)
- [W19 · Security model – OPC Unified Architecture - Part 1: Overview and Concepts](https://reference.opcfoundation.org/specs/OPC-10000-1/4.4.1)
- Internal Drive register — D03, D05, D13 (controlled references in the CatalystPod engineering report). Treat prior proposals as inputs to verify. Keep private links and raw material out of public issues.
== #9
[P0] [CP-B1] Specify offline site ownership and fleet synchronization
**Epic B · Facility and fleet software**  |  P0  |  CP-B1 · Specify offline site ownership and fleet synchronization
## Objective and rationale
Prevent duplicate actions and split ownership across a disconnected facility and the fleet service.
## Dependencies and scope
Use the reviewed outputs below as input baselines. Record their revisions. Drafts may use flagged assumptions, but acceptance depends on resolving these inputs.
- #6 — Allocate module interfaces and local control authority
- #8 — Divide tenant, management, OT and safety trust zones
## Technical approach and deliverables
1. Inventory applicable sources, versions and missing inputs. Agree the measurement boundary and failure cases with the reviewer.
2. Define site-owned actual state, versioned desired state, lease expiry, durable outbox, inbox deduplication and conflict quarantine. Specify GET /sites/{id}/snapshot and POST /sync/batches with sequence, epoch, schema, digest and cursor.
3. Deliver the analysis, worked examples, decision rationale and a verification matrix with expected outcomes and evidence gaps.
Proposed paths in `CatalystPod/model` · `software/B1.md`, `validation/B1.md` and `decisions/B1.md`. These are future documentation locations. No repository initialization or implementation in this assignment.
**Software contract** — Supply versioned request, event and error examples, identity scopes, retries, compatibility tests, deployment boundary, rollback, health metrics and audit fields. Use synthetic fixtures only. No live endpoints.
## Acceptance and verification
- [ ] Trace a proposed 24-hour synthetic partition with duplicate, reordered, expired and conflicting updates.
- [ ] Zero duplicate effects, explicit gaps and no replayed commands.
- [ ] Size disk from event rate and retention.
Independent verification — A second discipline reviewer reproduces the principal calculation or walks the example transitions against the cited evidence. Record discrepancies, limitations and the disposition of each check. Keep estimates, models and physical observations distinct.
## Ownership, safety and completion
- Required disciplines — platform, SRE, data, networking and OT integration.
- Complexity — L · 6–10 engineering days. Assumes desk research, available documentation and one review cycle. Excludes procurement, lab and approval lead times.
- Safety and security — Planning only. Use redacted evidence, least privilege and independent local safeguards. No equipment operation, live changes, purchasing or deployment. Qualified humans own safety decisions. Authors and agents cannot approve their own work.
- Done when a versioned evidence package, requirement links, review result, unresolved risks with owners and decision or justified hold are recorded. A hold does not qualify a product.
## Sources to check
- [W01 · Guide to Operational Technology (OT) Security](https://csrc.nist.gov/pubs/sp/800/82/r3/final)
- [W70 · Air-Gap Install | K3s](https://docs.k3s.io/installation/airgap)
- [W71 · JetStream | NATS Documentation](https://docs.nats.io/concepts/jetstream)
- Internal Drive register — D05, D10, D11, D13 (controlled references in the CatalystPod engineering report). Treat prior proposals as inputs to verify. Keep private links and raw material out of public issues.
== #11
[P0] [CP-C1] Check rack fit, access and replacement paths for three enclosures
**Epic C · Mechanical modules and transport**  |  P0  |  CP-C1 · Check rack fit, access and replacement paths for three enclosures
## Objective and rationale
A count of rack units ignores shell width, working space and removal depth. Determine the first binding constraint.
## Dependencies and scope
Use the reviewed outputs below as input baselines. Record their revisions. Drafts may use flagged assumptions, but acceptance depends on resolving these inputs.
- #1 — Reconcile the source register and conflicting capacity claims
- #2 — Define the first customer workload and service acceptance envelope
## Technical approach and deliverables
1. Inventory applicable sources, versions and missing inputs. Agree the measurement boundary and failure cases with the reviewer.
2. Dimension 20 ft, 40 ft high-cube and purpose-built alternatives in plan and section. Subtract lining, egress, door swing, containment, cable radius, manifold and extraction paths. Compare 1U, 2U and accelerator elevations.
3. Deliver the analysis, worked examples, decision rationale and a verification matrix with expected outcomes and evidence gaps.
Proposed paths in `CatalystPod/model` · `hardware/mechanical/C1.md`, `validation/C1.md` and `decisions/C1.md`. These are future documentation locations. No repository initialization or implementation in this assignment.
**Engineering evidence** — Identify calculation inputs and units, concept drawings, part limits, model assumptions, inspection points and future prototype or qualification tests. Mark inapplicable items with reasons. Include configuration, instruments, review authority and stop criteria.
## Acceptance and verification
- [ ] Show scaled usable envelopes, at least one rejected layout and the effect of reserving 4U per rack.
- [ ] Demonstrate a complete heaviest-unit extraction path or mark the layout infeasible.
Independent verification — A second discipline reviewer reproduces the principal calculation or walks the example transitions against the cited evidence. Record discrepancies, limitations and the disposition of each check. Keep estimates, models and physical observations distinct.
## Ownership, safety and completion
- Required disciplines — mechanical, structural, logistics and service engineering.
- Complexity — L · 6–10 engineering days. Assumes desk research, available documentation and one review cycle. Excludes procurement, lab and approval lead times.
- Safety and security — Planning only. Use redacted evidence, least privilege and independent local safeguards. No equipment operation, live changes, purchasing or deployment. Qualified humans own safety decisions. Authors and agents cannot approve their own work.
- Done when a versioned evidence package, requirement links, review result, unresolved risks with owners and decision or justified hold are recorded. A hold does not qualify a product.
## Sources to check
- [W04 · 40' Standard High Cube - Hapag-Lloyd](https://www.hapag-lloyd.com/en/services-information/cargo-fleet/container/40-standard-high-cube.html)
- [W46 · Vertiv VR3100 rack drawing](https://www.vertiv.com/4a8570/globalassets/products/facilities-enclosures-and-racks/racks-and-containment/vertiv-vr-rack2/vertiv-vr3100-submittal-drawing.pdf#page=1)
- [W03 · NVIDIA DGX H100/H200 User Guide](https://docs.nvidia.com/dgx/dgxh100-user-guide/dgxh100-user-guide.pdf#page=11)
- [W47 · Dell PowerEdge R760](https://i.dell.com/sites/csdocuments/Product_Docs/en/poweredge-r760-spec-sheet.pdf#page=1)
- Internal Drive register — D03, D05 (controlled references in the CatalystPod engineering report). Treat prior proposals as inputs to verify. Keep private links and raw material out of public issues.
== #12
[P0] [CP-D1] Rebuild IT load and heat budgets from equipment profiles
**Epic D · Power and energy systems**  |  P0  |  CP-D1 · Rebuild IT load and heat budgets from equipment profiles
## Objective and rationale
Distinguish average IT energy, coincident peak, transient demand and nameplate limits. Chassis height is an unreliable wattage proxy.
## Dependencies and scope
Use the reviewed outputs below as input baselines. Record their revisions. Drafts may use flagged assumptions, but acceptance depends on resolving these inputs.
- #1 — Reconcile the source register and conflicting capacity claims
- #2 — Define the first customer workload and service acceptance envelope
## Technical approach and deliverables
1. Inventory applicable sources, versions and missing inputs. Agree the measurement boundary and failure cases with the reviewer.
2. Build CPU 1U, 2U and GPU load schedules including memory, networking, storage and control auxiliaries. Derive rack, module and site totals with explicit meter boundaries, utilization, diversity and uncertainty.
3. Deliver the analysis, worked examples, decision rationale and a verification matrix with expected outcomes and evidence gaps.
Proposed paths in `CatalystPod/model` · `power/D1.md`, `validation/D1.md` and `decisions/D1.md`. These are future documentation locations. No repository initialization or implementation in this assignment.
**Engineering evidence** — Identify calculation inputs and units, concept drawings, part limits, model assumptions, inspection points and future prototype or qualification tests. Mark inapplicable items with reasons. Include configuration, instruments, review authority and stop criteria.
## Acceptance and verification
- [ ] Reproduce the historic arithmetic, a derated case and a manufacturer-bounded GPU case.
- [ ] Separate kW, kVA and kWh.
- [ ] Identify missing transient data and avoid adding redundant PSU ratings or counting losses twice.
Independent verification — A second discipline reviewer reproduces the principal calculation or walks the example transitions against the cited evidence. Record discrepancies, limitations and the disposition of each check. Keep estimates, models and physical observations distinct.
## Ownership, safety and completion
- Required disciplines — licensed electrical, utility, power electronics and fire engineering.
- Complexity — L · 6–10 engineering days. Assumes desk research, available documentation and one review cycle. Excludes procurement, lab and approval lead times.
- Safety and security — Planning only. Use redacted evidence, least privilege and independent local safeguards. No equipment operation, live changes, purchasing or deployment. Qualified humans own safety decisions. Authors and agents cannot approve their own work.
- Done when a versioned evidence package, requirement links, review result, unresolved risks with owners and decision or justified hold are recorded. A hold does not qualify a product.
## Sources to check
- [W03 · NVIDIA DGX H100/H200 User Guide](https://docs.nvidia.com/dgx/dgxh100-user-guide/dgxh100-user-guide.pdf#page=11)
- [W47 · Dell PowerEdge R760](https://i.dell.com/sites/csdocuments/Product_Docs/en/poweredge-r760-spec-sheet.pdf#page=1)
- [W26 · ISO/IEC 30134-2 power usage effectiveness](https://www.iso.org/standard/30134-2)
- [W75 · Power Capping Framework — The Linux Kernel documentation](https://docs.kernel.org/power/powercap/powercap.html)
- Internal Drive register — D01, D03, D05, D12, D15 (controlled references in the CatalystPod engineering report). Treat prior proposals as inputs to verify. Keep private links and raw material out of public issues.
== #13
[P0] [CP-D2] Compare service entrance, distribution and conversion topologies
**Epic D · Power and energy systems**  |  P0  |  CP-D2 · Compare service entrance, distribution and conversion topologies
## Objective and rationale
Define power paths and credible single failures before equipment sizing. A nominal distribution board rating cannot establish deliverable IT capacity.
## Dependencies and scope
Use the reviewed outputs below as input baselines. Record their revisions. Drafts may use flagged assumptions, but acceptance depends on resolving these inputs.
- #12 — Rebuild IT load and heat budgets from equipment profiles
- #7 — Map site and product obligations to evidence and signatories
- #6 — Allocate module interfaces and local control authority
## Technical approach and deliverables
1. Inventory applicable sources, versions and missing inputs. Agree the measurement boundary and failure cases with the reviewer.
2. Sketch conceptual utility, transformer, switchgear, UPS, busway, rack PDU and meter paths. Compare AC and rack DC conversion, A/B feeds, bypass states and common points. Request fault level and power-quality inputs in the evidence list.
3. Deliver the analysis, worked examples, decision rationale and a verification matrix with expected outcomes and evidence gaps.
Proposed paths in `CatalystPod/model` · `power/D2.md`, `validation/D2.md` and `decisions/D2.md`. These are future documentation locations. No repository initialization or implementation in this assignment.
**Engineering evidence** — Identify calculation inputs and units, concept drawings, part limits, model assumptions, inspection points and future prototype or qualification tests. Mark inapplicable items with reasons. Include configuration, instruments, review authority and stop criteria.
## Acceptance and verification
- [ ] One-line alternatives show normal, maintenance and one-feed-loss budgets with power factor, losses, harmonics and derating.
- [ ] Every meter and protective boundary has an owner.
- [ ] Missing utility inputs block final ratings.
Independent verification — A second discipline reviewer reproduces the principal calculation or walks the example transitions against the cited evidence. Record discrepancies, limitations and the disposition of each check. Keep estimates, models and physical observations distinct.
## Ownership, safety and completion
- Required disciplines — licensed electrical, utility, power electronics and fire engineering.
- Complexity — L · 6–10 engineering days. Assumes desk research, available documentation and one review cycle. Excludes procurement, lab and approval lead times.
- Safety and security — Planning only. Use redacted evidence, least privilege and independent local safeguards. No equipment operation, live changes, purchasing or deployment. Qualified humans own safety decisions. Authors and agents cannot approve their own work.
- Done when a versioned evidence package, requirement links, review result, unresolved risks with owners and decision or justified hold are recorded. A hold does not qualify a product.
## Sources to check
- [W12 · IEC 60364-1:2025 | IEC](https://webstore.iec.ch/en/publication/63699)
- [W73 · IEC 61439-1:2020 | IEC](https://webstore.iec.ch/en/publication/32338)
- [W48 · MasterPact selection guide](https://download.se.com/files?p_Doc_Ref=LVPED216026EN_WEB&p_File_name=LVPED216026EN.pdf#page=30)
- [W83 · Canalis KN | Schneider Electric Ireland](https://www.se.com/ie/en/product-range/1752-canalis-kn/)
- Internal Drive register — D01, D03, D05, D12, D15 (controlled references in the CatalystPod engineering report). Treat prior proposals as inputs to verify. Keep private links and raw material out of public issues.
== #14
[P0] [CP-D3] Specify UPS, battery and standby autonomy cases
**Epic D · Power and energy systems**  |  P0  |  CP-D3 · Specify UPS, battery and standby autonomy cases
## Objective and rationale
Bridge the correct critical load without confusing energy duration with available discharge power. Protection and safe shutdown must survive compute shedding.
## Dependencies and scope
Use the reviewed outputs below as input baselines. Record their revisions. Drafts may use flagged assumptions, but acceptance depends on resolving these inputs.
- #13 — Compare service entrance, distribution and conversion topologies
- #5 — Inventory hazardous energy and allocate independent safeguards
## Technical approach and deliverables
1. Inventory applicable sources, versions and missing inputs. Agree the measurement boundary and failure cases with the reviewer.
2. Profile critical auxiliaries, cooling coast-down, startup, transfer and shutdown. Model end-of-life usable energy, inverter limits, temperature, generator availability, fuel, battery chemistry and fire isolation.
3. Deliver the analysis, worked examples, decision rationale and a verification matrix with expected outcomes and evidence gaps.
Proposed paths in `CatalystPod/model` · `power/D3.md`, `validation/D3.md` and `decisions/D3.md`. These are future documentation locations. No repository initialization or implementation in this assignment.
**Engineering evidence** — Identify calculation inputs and units, concept drawings, part limits, model assumptions, inspection points and future prototype or qualification tests. Mark inapplicable items with reasons. Include configuration, instruments, review authority and stop criteria.
## Acceptance and verification
- [ ] Compare two autonomy windows at beginning and end of life.
- [ ] Demonstrate response to refused transfer, unavailable string and generator failure.
- [ ] Name missing discharge curves and qualified fire-review authority.
Independent verification — A second discipline reviewer reproduces the principal calculation or walks the example transitions against the cited evidence. Record discrepancies, limitations and the disposition of each check. Keep estimates, models and physical observations distinct.
## Ownership, safety and completion
- Required disciplines — licensed electrical, utility, power electronics and fire engineering.
- Complexity — M · 3–5 engineering days. Assumes desk research, available documentation and one review cycle. Excludes procurement, lab and approval lead times.
- Safety and security — Planning only. Use redacted evidence, least privilege and independent local safeguards. No equipment operation, live changes, purchasing or deployment. Qualified humans own safety decisions. Authors and agents cannot approve their own work.
- Done when a versioned evidence package, requirement links, review result, unresolved risks with owners and decision or justified hold are recorded. A hold does not qualify a product.
## Sources to check
- [W09 · Eaton 93PM UPS](https://www.eaton.com/content/dam/eaton/products/backup-power-ups-surge-it-power-distribution/backup-power-ups/eaton-93pm-ups/Eaton-93pm-ups-100-500kva-datasheet-ps153023en.pdf#page=2)
- [W28 · GVSUPS100KMHS - Galaxy VS UPS 100kW 400V for external batteries, halogen-free, marine cert](https://www.se.com/fr/fr/product/GVSUPS100KMHS/galaxy-vs-ups-100kw-400v-for-external-batteries-halogenfree-marine-certified/)
- [W49 · Vertiv EnergyCore Lithium 7](https://www.vertiv.com/493385/globalassets/shared/energycore-li7-installation-manual-.pdf#page=69)
- [W11 · NFPA 855 Standard Development](https://www.nfpa.org/codes-and-standards/nfpa/855)
- Internal Drive register — D01, D03, D05, D12, D15 (controlled references in the CatalystPod engineering report). Treat prior proposals as inputs to verify. Keep private links and raw material out of public issues.
== #16
[P0] [CP-E1] Screen cooling methods against density, climate and maintenance
**Epic E · Cooling and water systems**  |  P0  |  CP-E1 · Screen cooling methods against density, climate and maintenance
## Objective and rationale
Select viable heat paths for CPU and accelerator cases. A server liquid rating leaves residual room heat and a final sink to check.
## Dependencies and scope
Use the reviewed outputs below as input baselines. Record their revisions. Drafts may use flagged assumptions, but acceptance depends on resolving these inputs.
- #12 — Rebuild IT load and heat budgets from equipment profiles
- #11 — Check rack fit, access and replacement paths for three enclosures
## Technical approach and deliverables
1. Inventory applicable sources, versions and missing inputs. Agree the measurement boundary and failure cases with the reviewer.
2. Compare contained air, rear-door, direct-to-chip, immersion, dry and evaporative rejection, economizers and chilled backup. Balance sensible heat, fan and pump losses, ambient extremes, approach, humidity and water availability.
3. Deliver the analysis, worked examples, decision rationale and a verification matrix with expected outcomes and evidence gaps.
Proposed paths in `CatalystPod/model` · `cooling/E1.md`, `validation/E1.md` and `decisions/E1.md`. These are future documentation locations. No repository initialization or implementation in this assignment.
**Engineering evidence** — Identify calculation inputs and units, concept drawings, part limits, model assumptions, inspection points and future prototype or qualification tests. Mark inapplicable items with reasons. Include configuration, instruments, review authority and stop criteria.
## Acceptance and verification
- [ ] For two climates and three load cases document heat at each boundary, residual air load, PUE and WUE assumptions, service access and rejection reason.
- [ ] Mark unavailable OEM fluid approval as unresolved.
Independent verification — A second discipline reviewer reproduces the principal calculation or walks the example transitions against the cited evidence. Record discrepancies, limitations and the disposition of each check. Keep estimates, models and physical observations distinct.
## Ownership, safety and completion
- Required disciplines — thermal, mechanical, water chemistry and environmental engineering.
- Complexity — L · 6–10 engineering days. Assumes desk research, available documentation and one review cycle. Excludes procurement, lab and approval lead times.
- Safety and security — Planning only. Use redacted evidence, least privilege and independent local safeguards. No equipment operation, live changes, purchasing or deployment. Qualified humans own safety decisions. Authors and agents cannot approve their own work.
- Done when a versioned evidence package, requirement links, review result, unresolved risks with owners and decision or justified hold are recorded. A hold does not qualify a product.
## Sources to check
- [W05 · CHAPTER 20. DATA CENTERS AND TELECOMMUNICATION FACILITIES](https://handbook.ashrae.org/Handbooks/A23/SI/A23_Ch20/a23_ch20_si.aspx)
- [W23 · Best Practices Guide for Energy-Efficient Data Center Design](https://www.energy.gov/sites/default/files/2024-07/best-practice-guide-data-center-design.pdf#page=37)
- [W08 · Vertiv™ Liebert® XDU 450](https://www.vertiv.com/495eb5/globalassets/products/thermal-management/high-density-solutions/vertiv-liebert-xdu-coolant-distribution-units/vertiv-liebert-xdu450-cdu-ds-a4-emea-mka4l0ukxduds450-web.pdf#page=1)
- [W79 · Smartpod Exo our Immersion Cooling Solution | Submer](https://submer.com/smartpod/exo/)
- Internal Drive register — D01, D02, D03, D05 (controlled references in the CatalystPod engineering report). Treat prior proposals as inputs to verify. Keep private links and raw material out of public issues.
== #46
[P1] [CP-B7] Allocate network, storage and failure domains
**Epic B · Facility and fleet software**  |  P1  |  CP-B7 · Allocate network, storage and failure domains
## Objective and rationale
Ensure a storage rebuild or tenant burst cannot disrupt local management. Logical redundancy may share one physical path.
## Dependencies and scope
Use the reviewed outputs below as input baselines. Record their revisions. Drafts may use flagged assumptions, but acceptance depends on resolving these inputs.
- #25 — Design compute, storage and network placement contracts
- #8 — Divide tenant, management, OT and safety trust zones
## Technical approach and deliverables
1. Inventory applicable sources, versions and missing inputs. Agree the measurement boundary and failure cases with the reviewer.
2. Specify /capacity snapshots for switch ports, oversubscription, latency, storage tiers, replication factor, usable capacity and rebuild traffic. Draw dual carriers, independent management, storage, tenant and control paths.
3. Deliver the analysis, worked examples, decision rationale and a verification matrix with expected outcomes and evidence gaps.
Proposed paths in `CatalystPod/model` · `software/B7.md`, `validation/B7.md` and `decisions/B7.md`. These are future documentation locations. No repository initialization or implementation in this assignment.
**Software contract** — Supply versioned request, event and error examples, identity scopes, retries, compatibility tests, deployment boundary, rollback, health metrics and audit fields. Use synthetic fixtures only. No live endpoints.
## Acceptance and verification
- [ ] Reconcile link and disk budgets during one uplink loss and one storage rebuild.
- [ ] Identify every shared conduit and show the admission decision when reserve is exhausted.
Independent verification — A second discipline reviewer reproduces the principal calculation or walks the example transitions against the cited evidence. Record discrepancies, limitations and the disposition of each check. Keep estimates, models and physical observations distinct.
## Ownership, safety and completion
- Required disciplines — platform, SRE, data, networking and OT integration.
- Complexity — M · 3–5 engineering days. Assumes desk research, available documentation and one review cycle. Excludes procurement, lab and approval lead times.
- Safety and security — Planning only. Use redacted evidence, least privilege and independent local safeguards. No equipment operation, live changes, purchasing or deployment. Qualified humans own safety decisions. Authors and agents cannot approve their own work.
- Done when a versioned evidence package, requirement links, review result, unresolved risks with owners and decision or justified hold are recorded. A hold does not qualify a product.
## Sources to check
- [W03 · NVIDIA DGX H100/H200 User Guide](https://docs.nvidia.com/dgx/dgxh100-user-guide/dgxh100-user-guide.pdf#page=11)
- [W67 · About | ns-3](https://www2.nsnam.org/about/)
- [W01 · Guide to Operational Technology (OT) Security](https://csrc.nist.gov/pubs/sp/800/82/r3/final)
- Internal Drive register — D05, D10, D11, D13 (controlled references in the CatalystPod engineering report). Treat prior proposals as inputs to verify. Keep private links and raw material out of public issues.
== #18
[P0] [CP-F1] Allocate bought and custom electronics by module
**Epic F · Electronics and firmware**  |  P0  |  CP-F1 · Allocate bought and custom electronics by module
## Objective and rationale
Avoid accepting custom power or protection liability without measurable benefit. Identify where sensor or gateway ownership creates differentiation.
## Dependencies and scope
Use the reviewed outputs below as input baselines. Record their revisions. Drafts may use flagged assumptions, but acceptance depends on resolving these inputs.
- #6 — Allocate module interfaces and local control authority
- #12 — Rebuild IT load and heat budgets from equipment profiles
- #5 — Inventory hazardous energy and allocate independent safeguards
## Technical approach and deliverables
1. Inventory applicable sources, versions and missing inputs. Agree the measurement boundary and failure cases with the reviewer.
2. Catalog PDU, AC/DC conversion, backplane, BMS, EMS, cooling PLC, embedded gateway and sensor board. Compare standard part, integrated product, outsourced custom assembly and internal design against isolation, environment and service needs.
3. Deliver the analysis, worked examples, decision rationale and a verification matrix with expected outcomes and evidence gaps.
Proposed paths in `CatalystPod/model` · `electronics/F1.md`, `validation/F1.md` and `decisions/F1.md`. These are future documentation locations. No repository initialization or implementation in this assignment.
**Engineering evidence** — Identify calculation inputs and units, concept drawings, part limits, model assumptions, inspection points and future prototype or qualification tests. Mark inapplicable items with reasons. Include configuration, instruments, review authority and stop criteria.
## Acceptance and verification
- [ ] Every item has candidate or gap, input/output envelope, mounting, software dependency, failure mode, approval and test evidence.
- [ ] Reject custom critical protection without a separate qualification case.
Independent verification — A second discipline reviewer reproduces the principal calculation or walks the example transitions against the cited evidence. Record discrepancies, limitations and the disposition of each check. Keep estimates, models and physical observations distinct.
## Ownership, safety and completion
- Required disciplines — electronics, embedded software, controls and production test.
- Complexity — L · 6–10 engineering days. Assumes desk research, available documentation and one review cycle. Excludes procurement, lab and approval lead times.
- Safety and security — Planning only. Use redacted evidence, least privilege and independent local safeguards. No equipment operation, live changes, purchasing or deployment. Qualified humans own safety decisions. Authors and agents cannot approve their own work.
- Done when a versioned evidence package, requirement links, review result, unresolved risks with owners and decision or justified hold are recorded. A hold does not qualify a product.
## Sources to check
- [W27 · SIMATIC S7-1200 G2 manual](https://support.industry.siemens.com/cs/attachments/109972011/S71200_G2_system_manual_en-US.pdf#page=332)
- [W65 · NetBotz NBRK0750](https://iportal.se.com/Contents/docs/UPS-NBRK0750_DATA%20SHEET.PDF#page=1)
- [W58 · Rittal Open Rack V3](https://www.opencompute.org/marketplace/facilities-physical-infrastructure/rittal-open-rack-v3-orv3/)
- [W73 · IEC 61439-1:2020 | IEC](https://webstore.iec.ch/en/publication/32338)
- Internal Drive register — D03, D05, D06 (controlled references in the CatalystPod engineering report). Treat prior proposals as inputs to verify. Keep private links and raw material out of public issues.
== #24
[P1] [CP-B3] Design the facility telemetry gateway and meter reconciliation
**Epic B · Facility and fleet software**  |  P1  |  CP-B3 · Design the facility telemetry gateway and meter reconciliation
## Objective and rationale
Align electrical, thermal and environmental readings without trusting stale sensor values or double-counting nested meters.
## Dependencies and scope
Use the reviewed outputs below as input baselines. Record their revisions. Drafts may use flagged assumptions, but acceptance depends on resolving these inputs.
- #9 — Specify offline site ownership and fleet synchronization
- #10 — Specify inventory, enrollment and hardware replacement records
- #12 — Rebuild IT load and heat budgets from equipment profiles
## Technical approach and deliverables
1. Inventory applicable sources, versions and missing inputs. Agree the measurement boundary and failure cases with the reviewer.
2. Map read-only Redfish, OPC UA and isolated legacy points into POST /observations: asset, signal, unit, event time, ingest time, quality, source, sequence and calibration revision. Document retention and alarm routing.
3. Deliver the analysis, worked examples, decision rationale and a verification matrix with expected outcomes and evidence gaps.
Proposed paths in `CatalystPod/model` · `software/B3.md`, `validation/B3.md` and `decisions/B3.md`. These are future documentation locations. No repository initialization or implementation in this assignment.
**Software contract** — Supply versioned request, event and error examples, identity scopes, retries, compatibility tests, deployment boundary, rollback, health metrics and audit fields. Use synthetic fixtures only. No live endpoints.
## Acceptance and verification
- [ ] Replay a duplicate counter, reset, missing interval, wrong unit and clock jump on paper.
- [ ] Show a complete hourly energy balance with stated tolerance.
- [ ] Gaps cannot silently become zeros.
Independent verification — A second discipline reviewer reproduces the principal calculation or walks the example transitions against the cited evidence. Record discrepancies, limitations and the disposition of each check. Keep estimates, models and physical observations distinct.
## Ownership, safety and completion
- Required disciplines — platform, SRE, data, networking and OT integration.
- Complexity — L · 6–10 engineering days. Assumes desk research, available documentation and one review cycle. Excludes procurement, lab and approval lead times.
- Safety and security — Planning only. Use redacted evidence, least privilege and independent local safeguards. No equipment operation, live changes, purchasing or deployment. Qualified humans own safety decisions. Authors and agents cannot approve their own work.
- Done when a versioned evidence package, requirement links, review result, unresolved risks with owners and decision or justified hold are recorded. A hold does not qualify a product.
## Sources to check
- [W02 · DMTF Redfish data model](https://redfish.dmtf.org/schemas/v1/DSP0268_2025.3.pdf#page=1666)
- [W19 · Security model – OPC Unified Architecture - Part 1: Overview and Concepts](https://reference.opcfoundation.org/specs/OPC-10000-1/4.4.1)
- [W26 · ISO/IEC 30134-2 power usage effectiveness](https://www.iso.org/standard/30134-2)
- [W06 · ISO/IEC 30134-9 water usage effectiveness](https://www.iso.org/standard/77692.html)
- Internal Drive register — D05, D10, D11, D13 (controlled references in the CatalystPod engineering report). Treat prior proposals as inputs to verify. Keep private links and raw material out of public issues.
== #19
[P0] [CP-G1] Specify the advisory permission and command approval model
**Epic G · Industrial AI and automation**  |  P0  |  CP-G1 · Specify the advisory permission and command approval model
## Objective and rationale
Prevent an AI recommendation from becoming a physical action on its own. Preserve local veto under all conditions.
## Dependencies and scope
Use the reviewed outputs below as input baselines. Record their revisions. Drafts may use flagged assumptions, but acceptance depends on resolving these inputs.
- #8 — Divide tenant, management, OT and safety trust zones
- #6 — Allocate module interfaces and local control authority
## Technical approach and deliverables
1. Inventory applicable sources, versions and missing inputs. Agree the measurement boundary and failure cases with the reviewer.
2. Define POST /proposals with identity, scope, evidence, bounded recommendation, expiry, risk, human approvals, local state recheck, audit, rollback and rate cap. Keep plant command credentials outside agent tools.
3. Deliver the analysis, worked examples, decision rationale and a verification matrix with expected outcomes and evidence gaps.
Proposed paths in `CatalystPod/model` · `automation/G1.md`, `validation/G1.md` and `decisions/G1.md`. These are future documentation locations. No repository initialization or implementation in this assignment.
**Software contract** — Supply versioned request, event and error examples, identity scopes, retries, compatibility tests, deployment boundary, rollback, health metrics and audit fields. Use synthetic fixtures only. No live endpoints.
## Acceptance and verification
- [ ] Document denial of self-approval, replay, stale telemetry, excessive request rate, manual override conflict and WAN loss.
- [ ] Trace a valid recommendation only to an authorized human decision.
Independent verification — A second discipline reviewer reproduces the principal calculation or walks the example transitions against the cited evidence. Record discrepancies, limitations and the disposition of each check. Keep estimates, models and physical observations distinct.
## Ownership, safety and completion
- Required disciplines — ML, industrial automation, operations and independent functional safety.
- Complexity — M · 3–5 engineering days. Assumes desk research, available documentation and one review cycle. Excludes procurement, lab and approval lead times.
- Safety and security — Planning only. Use redacted evidence, least privilege and independent local safeguards. No equipment operation, live changes, purchasing or deployment. Qualified humans own safety decisions. Authors and agents cannot approve their own work.
- Done when a versioned evidence package, requirement links, review result, unresolved risks with owners and decision or justified hold are recorded. A hold does not qualify a product.
## Sources to check
- [W31 · Artificial Intelligence Risk Management Framework (AI RMF 1.0)](https://www.nist.gov/publications/artificial-intelligence-risk-management-framework-ai-rmf-10)
- [W01 · Guide to Operational Technology (OT) Security](https://csrc.nist.gov/pubs/sp/800/82/r3/final)
- [W30 · Safety and functional safety](https://www.iec.ch/functional-safety)
- Internal Drive register — D03, D06, D07, D08, D13 (controlled references in the CatalystPod engineering report). Treat prior proposals as inputs to verify. Keep private links and raw material out of public issues.
== #28
[P1] [CP-C2] Define structural, transport and lift qualification inputs
**Epic C · Mechanical modules and transport**  |  P1  |  CP-C2 · Define structural, transport and lift qualification inputs
## Objective and rationale
Modification and concentrated loads can invalidate transport assumptions. Compare dry transport with installed wet mass.
## Dependencies and scope
Use the reviewed outputs below as input baselines. Record their revisions. Drafts may use flagged assumptions, but acceptance depends on resolving these inputs.
- #11 — Check rack fit, access and replacement paths for three enclosures
- #7 — Map site and product obligations to evidence and signatories
## Technical approach and deliverables
1. Inventory applicable sources, versions and missing inputs. Agree the measurement boundary and failure cases with the reviewer.
2. Prepare a mass and center-of-gravity ledger, support reactions, point loads, restraints, lifting sketch and load cases for road, handling, wind, snow and seismic actions. Record cutouts, vibration limits and approval authority.
3. Deliver the analysis, worked examples, decision rationale and a verification matrix with expected outcomes and evidence gaps.
Proposed paths in `CatalystPod/model` · `hardware/mechanical/C2.md`, `validation/C2.md` and `decisions/C2.md`. These are future documentation locations. No repository initialization or implementation in this assignment.
**Engineering evidence** — Identify calculation inputs and units, concept drawings, part limits, model assumptions, inspection points and future prototype or qualification tests. Mark inapplicable items with reasons. Include configuration, instruments, review authority and stop criteria.
## Acceptance and verification
- [ ] Mass and reactions reconcile for dry and service states.
- [ ] Show the controlling uncertainty, supplier load limits or gaps, analysis correlation plan and independent structural review hold.
- [ ] No lift instructions.
Independent verification — A second discipline reviewer reproduces the principal calculation or walks the example transitions against the cited evidence. Record discrepancies, limitations and the disposition of each check. Keep estimates, models and physical observations distinct.
## Ownership, safety and completion
- Required disciplines — mechanical, structural, logistics and service engineering.
- Complexity — M · 3–5 engineering days. Assumes desk research, available documentation and one review cycle. Excludes procurement, lab and approval lead times.
- Safety and security — Planning only. Use redacted evidence, least privilege and independent local safeguards. No equipment operation, live changes, purchasing or deployment. Qualified humans own safety decisions. Authors and agents cannot approve their own work.
- Done when a versioned evidence package, requirement links, review result, unresolved risks with owners and decision or justified hold are recorded. A hold does not qualify a product.
## Sources to check
- [W52 · IMO container safety convention](https://wwwcdn.imo.org/localresources/en/publications/Documents/Flyers/Flyers/IC282E.pdf#page=2)
- [W46 · Vertiv VR3100 rack drawing](https://www.vertiv.com/4a8570/globalassets/products/facilities-enclosures-and-racks/racks-and-containment/vertiv-vr-rack2/vertiv-vr3100-submittal-drawing.pdf#page=1)
- [W24 · ISO/IEC 22237-1 data centre facilities](https://www.iso.org/standard/78550.html)
- Internal Drive register — D03, D05 (controlled references in the CatalystPod engineering report). Treat prior proposals as inputs to verify. Keep private links and raw material out of public issues.
== #42
[P1] [CP-N2] Model reliability, maintenance intervals and critical spares
**Epic N · Operations and asset lifecycle**  |  P1  |  CP-N2 · Model reliability, maintenance intervals and critical spares
## Objective and rationale
Quantify outage duration when parts, travel or specialist availability constrain repair. Avoid assuming independent failures.
## Dependencies and scope
Use the reviewed outputs below as input baselines. Record their revisions. Drafts may use flagged assumptions, but acceptance depends on resolving these inputs.
- #21 — Map engineering BOM to production and service configuration
- #26 — Specify alarm, incident and maintenance workflows
## Technical approach and deliverables
1. Inventory applicable sources, versions and missing inputs. Agree the measurement boundary and failure cases with the reviewer.
2. Develop FMEA, fault trees and a reliability block model. Separate detection, travel, logistics, repair and retest. Specify preventive tasks, vendor SLAs, stock, calibration and condition triggers.
3. Deliver the analysis, worked examples, decision rationale and a verification matrix with expected outcomes and evidence gaps.
Proposed paths in `CatalystPod/model` · `operations/N2.md`, `validation/N2.md` and `decisions/N2.md`. These are future documentation locations. No repository initialization or implementation in this assignment.
## Acceptance and verification
- [ ] Compare common-cause and independent loss for power and cooling.
- [ ] Calculate service impact for two lead times and identify top spares by avoided downtime.
- [ ] State uncertainty and required field records.
Independent verification — A second discipline reviewer reproduces the principal calculation or walks the example transitions against the cited evidence. Record discrepancies, limitations and the disposition of each check. Keep estimates, models and physical observations distinct.
## Ownership, safety and completion
- Required disciplines — site operations, reliability, service logistics, security and environmental management.
- Complexity — M · 3–5 engineering days. Assumes desk research, available documentation and one review cycle. Excludes procurement, lab and approval lead times.
- Safety and security — Planning only. Use redacted evidence, least privilege and independent local safeguards. No equipment operation, live changes, purchasing or deployment. Qualified humans own safety decisions. Authors and agents cannot approve their own work.
- Done when a versioned evidence package, requirement links, review result, unresolved risks with owners and decision or justified hold are recorded. A hold does not qualify a product.
## Sources to check
- [W84 · IEC 60812:2018 | IEC](https://webstore.iec.ch/en/publication/26359)
- [W24 · ISO/IEC 22237-1 data centre facilities](https://www.iso.org/standard/78550.html)
- [W50 · ISO 9001 quality management](https://www.iso.org/standard/9001?browse=ics)
- Internal Drive register — D01, D03, D04, D05 (controlled references in the CatalystPod engineering report). Treat prior proposals as inputs to verify. Keep private links and raw material out of public issues.
== #49
[P1] [CP-I4] Define factory acceptance and release evidence
**Epic I · Manufacturing and supply chain**  |  P1  |  CP-I4 · Define factory acceptance and release evidence
## Objective and rationale
Prevent shipment with incomplete test provenance or hidden common-mode failures.
## Dependencies and scope
Use the reviewed outputs below as input baselines. Record their revisions. Drafts may use flagged assumptions, but acceptance depends on resolving these inputs.
- #39 — Plan pilot assembly, inspection and manufacturing readiness
- #15 — Scope protection coordination, grounding and power-quality studies
- #17 — Plan thermal transient, airflow and failure validation
- #38 — Define supplier qualification and alternate-part controls
- #48 — Define the terrestrial prototype review package
- #32 — Specify boot trust, watchdog and update recovery
## Technical approach and deliverables
1. Inventory applicable sources, versions and missing inputs. Agree the measurement boundary and failure cases with the reviewer.
2. Draft factory acceptance test matrix, serial traveler, instrument calibration, safe test boundaries, simulated faults, hold points, deviation approval, retest and customer witness records. Map deferred tests to site acceptance.
3. Deliver the analysis, worked examples, decision rationale and a verification matrix with expected outcomes and evidence gaps.
Proposed paths in `CatalystPod/model` · `manufacturing/I4.md`, `validation/I4.md` and `decisions/I4.md`. These are future documentation locations. No repository initialization or implementation in this assignment.
**Engineering evidence** — Identify calculation inputs and units, concept drawings, part limits, model assumptions, inspection points and future prototype or qualification tests. Mark inapplicable items with reasons. Include configuration, instruments, review authority and stop criteria.
## Acceptance and verification
- [ ] Every safety-critical requirement has a method, expected result, witness and stop condition.
- [ ] Trace one rejected unit through rework and retest.
- [ ] No release with an open critical deviation.
Independent verification — A second discipline reviewer reproduces the principal calculation or walks the example transitions against the cited evidence. Record discrepancies, limitations and the disposition of each check. Keep estimates, models and physical observations distinct.
## Ownership, safety and completion
- Required disciplines — industrial engineering, procurement, quality and configuration management.
- Complexity — L · 6–10 engineering days. Assumes desk research, available documentation and one review cycle. Excludes procurement, lab and approval lead times.
- Safety and security — Planning only. Use redacted evidence, least privilege and independent local safeguards. No equipment operation, live changes, purchasing or deployment. Qualified humans own safety decisions. Authors and agents cannot approve their own work.
- Done when a versioned evidence package, requirement links, review result, unresolved risks with owners and decision or justified hold are recorded. A hold does not qualify a product.
## Sources to check
- [W50 · ISO 9001 quality management](https://www.iso.org/standard/9001?browse=ics)
- [W84 · IEC 60812:2018 | IEC](https://webstore.iec.ch/en/publication/26359)
- [W24 · ISO/IEC 22237-1 data centre facilities](https://www.iso.org/standard/78550.html)
- Internal Drive register — D03, D04, D05 (controlled references in the CatalystPod engineering report). Treat prior proposals as inputs to verify. Keep private links and raw material out of public issues.
