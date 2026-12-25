# Sources for electronics and firmware

Most vendor and standards sites were blocked by the working environment's network policy, so few pages could be opened. Each source is marked with how it was actually checked.

| Level | Meaning |
|---|---|
| R | Read directly at the stated revision |
| S | Seen only as a search-engine excerpt of the linked page. Open the page before relying on it |
| K | General engineering knowledge, no source checked. Treat as an assumption |

| Ref | Source | Level | Used for |
|---|---|---|---|
| MB | [MCUboot design.md](https://github.com/mcu-tools/mcuboot/blob/c06775a76b2fdb2a55d6ff2e28002e9bc7b92c5f/docs/design.md), commit `c06775a7`, 2026-12-23; release notes to 2.5.2 | R | Trial boot, revert, security counter. No text on key revocation was found in `docs/*.md` |
| W20 | [NIST SP 800-193](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-193.pdf) | S | Protect, detect, recover; authenticated update; authorised rollback |
| RFC | [RFC 9124](https://www.rfc-editor.org/rfc/rfc9124.html) | S | Manifest information elements |
| ZR | [Zephyr release process](https://docs.zephyrproject.org/latest/project/release_process.html) and [3.7 LTS announcement](https://www.zephyrproject.org/announcing-zephyr-3-7-new-long-term-support-release-of-zephyr-rtos/) | S | Support periods |
| ZW | [Zephyr task watchdog](https://docs.zephyrproject.org/latest/services/task_wdt/index.html) | S | Hardware watchdog fallback |
| LW | [Linux watchdog API](https://docs.kernel.org/watchdog/watchdog-api.html) | S | `nowayout` |
| RA | [RAUC reference](https://rauc.readthedocs.io/en/latest/reference.html) | S | Compatible string, boot attempts, mark-good |
| AR | [IEEE 802.1AR](https://1.ieee802.org/security/802-1ar/) | S | IDevID and LDevID |
| CRA | [EU Cyber Resilience Act reporting](https://digital-strategy.ec.europa.eu/en/policies/cra-reporting) | S | Reporting since 2026-09-11, main duties from 2027-12-11 |
| W27 | [S7-1200 G2 product page](https://www.siemens.com/s7-1200-g2) | S | Modbus TCP, fail-safe variants. OPC UA statements conflict between documents |
| W65 | [NetBotz 750](https://www.se.com/us/en/product/NBRK0750/rack-mount-security-and-environmental-appliance-netbotz-750) | S | Sensor counts |
| PM | [PowerLogic PM5560](https://www.se.com/au/en/product/METSEPM5560/power-meter-powerlogic-pm5560-2-ethernet-up-to-63th-harmonic-11mb-4di-2do-52-alarms) | S | Class 0.2S, Modbus |
| IOT | [IOT2050 operating instructions](https://cache.industry.siemens.com/dl/files/073/109974073/att_1295970/v1/iot2050_operating_instructions_en_en-US.pdf) | S | One serial port, 0 to 50 °C |
| W58 | [OCP ORv3 power shelf 1.0.1](https://www.opencompute.org/documents/ocp-open-rack-v3-power-shelf-rev-1-0-1-pdf/) | S | 15 kW, N+1, 48 V class |
| TI | [TI RS-485 design guide SLLA272](https://www.ti.com/document-viewer/lit/html/SLLA272D/GUID-46CBB394-E1DD-47D0-B4E2-118DFF92B3BB) | S | −7 to +12 V, 32 unit loads, length × rate below about 10⁷ |
| CIA | [CiA CANopen lower layers](https://can-cia.org/can-knowledge/canopen-lower-layers), [CAN FD](https://can-cia.org/can-knowledge/can-fd-the-basic-idea) | S | 25 m at 1 Mbit/s; 64-byte payload |
| MOD | [Modbus specifications](https://modbus.org/modbus-specifications) | S | Security variant with TLS on port 802 |
| UA | [OPC UA Part 4, DataValue](https://reference.opcfoundation.org/specs/OPC-10000-4/7.11), [Part 8 status codes](https://reference.opcfoundation.org/specs/OPC-10000-8/7.3) | S | Source timestamp, quality codes |
| I2C | [NXP UM10204](https://www.nxp.com/docs/en/user-guide/UM10204.pdf) | S | 400 pF bus limit |
| RF | [Redfish Sensor schema](https://redfish.dmtf.org/schemas/v1/Sensor.v1_13_0.json) | S | UCUM units, reading time, accuracy |
| PT | [WIKA on IEC 60751](https://blog.wika.com/en/knowhow/pt100-in-class-b-oder-f-03-what-does-iec-60751-say/) | S | Class A tolerance |
| NE | [Beckhoff NE43 range](https://infosys.beckhoff.com/content/1033/el3751/1607529995.html) | S | 3.6 and 21 mA fault levels |
| KC | [KiCad 8 command line](https://docs.kicad.org/8.0/en/cli/cli.html) | S | `pcb drc`, exit code 5 on violations |
