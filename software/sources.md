# Source register

Checked 2026-12-25. The documentation hosts could not be opened from this environment. Facts marked **search** come from search-engine extracts of the named primary page. A reviewer should open each page before relying on it. Facts marked **not checked** were not confirmed at all.

| ID | Source | Fact used | Status |
|---|---|---|---|
| S-NATS1 | [JetStream model deep dive](https://docs.nats.io/using-nats/developer/develop_jetstream/model_deep_dive) | The default duplicate-tracking window is 2 minutes. | search |
| S-NATS2 | [JetStream sync_interval](https://docs.nats.io/reference/config/jetstream/sync_interval) | File data is synced to disk every 2 minutes by default. `always` syncs every write. | search |
| S-SQL1 | [SQLite pragma synchronous](https://www.sqlite.org/pragma.html) | In WAL mode, `NORMAL` can lose recent commits on power loss. `FULL` syncs each commit. | search |
| S-PG1 | [PostgreSQL continuous archiving](https://www.postgresql.org/docs/current/continuous-archiving.html) | Point-in-time recovery needs a base backup and an unbroken archive from its start. | search |
| S-K3S1 | [K3s air-gap install](https://docs.k3s.io/installation/airgap) | Images can come from a private registry, a local directory or the embedded mirror. | search |
| S-K3S2 | [K3s embedded etcd](https://docs.k3s.io/datastore/ha-embedded), [requirements](https://docs.k3s.io/installation/requirements) | High availability needs an odd number of servers, three or more. A server needs at least 2 cores and 2 GB before workloads. | search |
| S-POD1 | [podman auto-update](https://docs.podman.io/en/v5.1.0/markdown/podman-auto-update.1.html) | Containers run under systemd. A failed restart rolls back to the previous image by default. | search |
| S-K8S1 | [Kubernetes GPU scheduling](https://kubernetes.io/docs/tasks/manage-gpus/scheduling-gpus/), [device plugins](https://kubernetes.io/docs/concepts/extend-kubernetes/compute-storage-net/device-plugins/) | Device-plugin GPUs are whole numbers and cannot be overcommitted. | search |
| S-NB1 | [NetBox introduction](https://netboxlabs.com/docs/netbox/introduction/), [devices](https://netboxlabs.com/docs/netbox/models/dcim/device/) | NetBox models the intended network, and automated import of live state is strongly discouraged. Devices carry serial, asset tag and rack position. | search |
| S-NB2 | NetBox licence and serial uniqueness | Apache 2.0 seen only on a mirror. Whether serials must be unique was not found. | not checked |
| S-SE1 | [EcoStruxure IT forum](https://community.se.com/t5/EcoStruxure-IT-forum/EcoStruxure-on-premise/td-p/228984) | IT Expert is the cloud product. Data Center Expert is the on-premises product. This is a community answer, not a contract. | search |
| S-SE2 | EcoStruxure export, API and licence terms | Nothing found. | not checked |
| S-RF1 | [Redfish data model](https://redfish.dmtf.org/schemas/v1/DSP0268_2025.3.pdf), [2025.4](https://www.dmtf.org/sites/default/files/standards/documents/DSP0268_2025.4.html) | `Sensor` has `Reading`, `ReadingUnits` (UCUM), `ReadingTime`, `LifetimeReading` and `SensorResetTime`. `ReadingTime` is the measurement time, not the access time. | search |
| S-RF2 | [Redfish remote attestation](https://www.dmtf.org/sites/default/files/OCP_Summit_2026-Remote_Attestation_of_Devices_with_Redfish_and_SPDM.pdf) | `ComponentIntegrity` can return signed SPDM measurements with a certificate link. | search |
| S-UA1 | [OPC UA Part 4, DataValue](https://reference.opcfoundation.org/specs/OPC-10000-4/7.11) | Severity is bits 30 and 31 of the StatusCode. Clients must check it before using a value and should prefer the source timestamp. | search |
| S-MB1 | [Modbus application protocol V1.1b3](https://www.modbus.org/modbus-specifications) | Functions 3 and 4 read registers. Functions 6 and 16 write them. Each register is sent high byte first. | search |
| S-MB2 | Modbus/TCP Security port and TLS details | Not confirmed. | not checked |
| S-NV1 | [DGX H100/H200 user guide](https://docs.nvidia.com/dgx/dgxh100-user-guide/introduction-to-dgxh100.html) | 10.2 kW maximum system power. Eight GPUs. H200 has 1,128 GB in total, 141 GB each. | search |
| S-NIST1 | [NIST SP 800-82 Rev. 3](https://csrc.nist.gov/pubs/sp/800/82/r3/final) | OT security guide, final September 2023, recommends segmentation. A Rev. 4 draft dated 2026-09-21 is listed. | search |
| S-NIST2 | [NIST SP 800-193](https://csrc.nist.gov/pubs/sp/800/193/final) | Firmware resiliency is organised as protection, detection and recovery. | search |
| S-NIST3 | [NIST AI RMF 1.0](https://www.nist.gov/publications/artificial-intelligence-risk-management-framework-ai-rmf-10) | Named in the issues. Content not opened. | not checked |
| S-ISO1 | [ISO/IEC 30134-2:2026](https://www.iso.org/standard/30134-2) | Second edition, published January 2026, replaces 2016. A corrigendum is listed. | search |
| S-DELL1 | [Dell PowerEdge R760](https://i.dell.com/sites/csdocuments/Product_Docs/en/poweredge-r760-spec-sheet.pdf) | Named in the issues. Not opened, and no value from it is used. | not checked |

The internal Drive register (D03, D05 to D08, D10, D11, D13) was not available to this session. No figure here comes from it.

## Consequences for the design

- **S-NATS1:** a 2-minute duplicate window cannot protect a 24-hour partition. Deduplication therefore lives in the receiver's database ([B1](B1.md)).
- **S-NATS2:** a single broker can acknowledge an event and lose it on power failure. The outbox therefore clears only when the final receiver acknowledges ([B6](B6.md)).
- **S-NB1:** NetBox suits planned layout. It is not the authority for enrolment or trust ([B2](B2.md)).
- **S-ISO1:** the 2016 edition should no longer be cited. The hourly ratio in [B3](B3.md) is not a PUE claim.
