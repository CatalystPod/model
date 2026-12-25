# Orbital evidence register

Accessed 2026-12-25. **Grade** says how the source was used, not how good it is.

- **R** read directly in the cited section.
- **X** official or first-party page, seen only as search excerpts. The page itself was not opened. Re-read before acceptance.
- **S** secondary or press source, seen as excerpts.
- **N** named by the issue or needed, not yet read. Nothing is quoted from it.

| ID | Source | Used for | Grade |
|---|---|---|---|
| L-E01 | [ESA Φ-sats programme](https://philab.esa.int/flagship-programmes/phi-sats-programme/) (W66) | Φ-sat-1 computed cloud masks on board to drop cloudy data before downlink. Launched 3 September 2020 | X |
| L-E02 | [In-sensor computing for EO](https://arxiv.org/html/2606.01271) | Reports 96 % accuracy and under 1 % false positives for the Φ-sat-1 network. Which excerpted paper states it needs confirming | S |
| L-E03 | [King et al. 2013, MODIS clouds](https://modis-atmosphere.gsfc.nasa.gov/sites/default/files/ModAtmo/King_et_al.2013.pdf) | Global cloud fraction about 67 %, land 55 %, ocean 72 % | X |
| L-E04 | [ISS National Lab, Spaceborne Computer](https://www.issnationallab.org/hpe-supercomputing-return-space/) | 9 of 20 solid-state disks failed. More correctable errors than ground controls. No data lost | X |
| L-E05 | [NASA small spacecraft state of the art, 2025](https://www.nasa.gov/wp-content/uploads/2026/05/soa-2026.pdf) (W16) | Parent report. Only the chapters below were seen | N |
| L-E06 | [ITU small-satellite handbook 2023](https://www.itu.int/dms_pub/itu-r/opb/hdb/R-HDB-65-2023-PDF-E.pdf) and [support page](https://www.itu.int/en/ITU-R/space/support/smallsat/Pages/default.aspx) (W33) | Advance publication is mandatory. Use within seven years. Filed through the national administration | X |
| L-E07 | [FCC 22-74](https://docs.fcc.gov/public/attachments/FCC-22-74A1.pdf) and [FCC 20-54](https://docs.fcc.gov/public/attachments/FCC-20-54A1.pdf) | Disposal within five years of mission end. Disposal success of 0.9 or more. Casualty risk below 1 in 10,000. Large-object collision below 0.001 | X |
| L-E08 | [ESA ESSB-ST-U-007 Issue 1](https://technology.esa.int/upload/media/DGHKMZ_6542582e18e33.pdf) (W18) | Identity, date and precedence over ECSS-U-AS-10C only. Its numbers were **not** seen | X |
| L-E09 | [SpaceX Rideshare Payload User's Guide, v11, August 2026](https://storage.googleapis.com/rideshare-static/Rideshare_Payload_Users_Guide.pdf) | Provider criteria in L2, by printed page | **R** |
| L-E10 | [GSFC-STD-7000B](https://standards.nasa.gov/standard/GSFC/GSFC-STD-7000) (W34) | Verification by test, thermal vacuum, EMC from MIL-STD-461G. Revalidation was due 2026-04-28, status not confirmed | X |
| L-E11 | [ECSS-Q-ST-60-15C Rev.1](https://ecss.nl/standard/ecss-q-st-60-15c-rev-1-radiation-hardness-assurance-20-march-2025/) (W17) | 20 March 2025. Covers total dose, displacement and single events for electronic parts. Margins not seen | X |
| L-E12 | [GR740 radiation summary](https://download.gaisler.com/products/gr740/doc/GR740-RADS-1-1-3_GR740_Radiation_Summary.pdf) | 300 krad(Si). No latch-up to 125 MeV·cm²/mg. Under 1e-5 errors per device-day in typical orbits | X |
| L-E13 | [AMD space devices](https://www.amd.com/en/solutions/aerospace-and-defense/space.html) and [Microchip radiation data](https://www.microchip.com/en-us/products/fpgas-and-plds/radiation-tolerant-fpgas/radiation-and-reliability-data) | Versal XQR listed at 100 to 120 krad. RTG4 above 100 krad. RT PolarFire figures not found | X |
| L-E14 | [Microchip PIC64-HPSC, October 2026](https://www.microchip.com/en-us/about/news-releases/products/microchip-achieves-key-program-milestones-for-pic64-hpsc-spaceflight-computing-series) and [NASA HPSC](https://www.nasa.gov/high-performance-spaceflight-computing-hpsc/) | Evaluation kits for select customers. Testing continues. Not confirmed as space qualified | X |
| L-E15 | [Google Suncatcher paper](https://arxiv.org/abs/2511.19468) | 67 MeV protons on a TPU. Memory irregular from 2 krad. No lasting failure to 15 krad on one chip. Host interrupts about one per 450 rad (CPU) and 400 rad (RAM) | X |
| L-E16 | [Shields-1 dosimetry](https://www.nasa.gov/wp-content/uploads/2022/09/shields-1_pleo_dosimetry_measurements_09062022.pdf) | 85°, 500 km, 0.20 cm aluminium: 1,383 rad a year trapped, plus about 750 rad from solar events | X |
| L-E17 | [NASA parts selection, 2024](https://www.nasa.gov/wp-content/uploads/2024/11/2024-learn-forum-11-radiation-and-parts-selection.pdf) and [NEPP slides](https://nepp.nasa.gov/docs/tasks/053-SmallSat-RHA/NEPP-CP-2023-Campola-SmallSat-LEARN-Forum-Presentation-Radiation-Effects-and-EEE-Parts-Selection-20230015379.pdf) (W80) | Commercial parts range from about 2 to 10 krad. No mass-efficient shield stops all single events. Exact page to confirm | X |
| L-E18 | [NIST SP 800-193](https://nvlpubs.nist.gov/nistpubs/SpecialPublications/NIST.SP.800-193.pdf) (W20) | Protect, detect, recover | X |
| L-E19 | [Rideshare pricing, February 2026](https://newspaceeconomy.ca/2026/02/27/spacex-rideshare-pricing-as-of-february-2026-what-it-costs-whats-included-and-how-buyers-budget-a-mission/) and [November 2026 change](https://www.advanced-television.com/2026/11/24/spacex-shifts-to-wholesale-rideshare-model/) | $350,000 to 50 kg, then $7,000/kg. $7,500/kg reported for 2027 | S |
| L-E20 | [TBIRD results](https://ntrs.nasa.gov/citations/20230007959) | 200 Gb/s from a 6U satellite, up to 4.8 TB in one pass | X |
| L-E21 | [Preliminary thermal analysis of small satellites](https://s3vi.ndc.nasa.gov/ssri-kb/static/resources/Preliminary_Thermal_Analysis_of_Small_Satellites.pdf) | Solar flux of 1,414 hot and 1,322 cold, W/m². File attribution to confirm | X |
| L-E22 | [NASA TFAWS orbital environments](https://tfaws.nasa.gov/wp-content/uploads/16.On-Orbit-Thermal-Environments-TFAWS-2023_SRickman.pdf) | Method for sun, albedo and Earth infrared. Albedo and infrared values here are our assumptions | X |
| L-E23 | [NASA power chapter 2026](https://www.nasa.gov/wp-content/uploads/2026/05/3-soa-power-2026-final.pdf) and [2024](https://www.nasa.gov/wp-content/uploads/2025/02/3-soa-power-2024.pdf) | Rigid arrays of 38.6, 53.6 and 84.5 W/kg | X |
| L-E24 | Same chapters | Lithium-ion cells of 150 to 265+ Wh/kg. Packs are lower. Cycle life not seen | X |
| L-E25 | [AWS Ground Station pricing](https://aws.amazon.com/ground-station/pricing/) and [third-party listing](https://spacenexus.us/marketplace/listings/aws-ground-station-as-a-service-mlh3vvjv) | Per-minute billing (official). $22 to $25 a minute wideband (listing only) | S |
| L-E26 | [van Berkel 2026](https://arxiv.org/abs/2607.14172), [BCG 2026](https://www.bcg.com/publications/2026/space-based-data-centers-cost-outlook), [IEEE Spectrum](https://spectrum.ieee.org/orbital-data-centers) | Published estimates put orbital compute at about 2.5 to more than 4 times ground cost today, at fleet scale | S |
| L-E27 | [NASA relay transition](https://www.nasa.gov/missions/tdrs/nasa-to-embrace-commercial-sector-fly-out-legacy-relay-fleet/) | TDRS takes no new missions. Commercial relay is the path | X |
| L-E28 | [SDLS implementation notes](https://docs.rs/crate/spacedls/0.4.0/source/src/core/sequence_number.rs) | CCSDS 355.0-B-2 uses sequence numbers against replay. The Blue Book was not read | S |
| L-E29 | [NASA thermal chapter 2026](https://www.nasa.gov/wp-content/uploads/2026/05/7-soa-thermal-2026-final.pdf) and [2018 ICES paper](https://s3vi.ndc.nasa.gov/ssri-kb/static/resources/ICES_2018_77.pdf) | Small deployable radiators are still in test. A modelled 6U rejects about 200 W with them, 90 W without. A half-scale unit rejected 54 W at 60 °C | X |
| L-E30 | [Google launch post](https://x.com/Google/status/2105803583648100611) and [IEEE on Starcloud-1](https://spectrum.ieee.org/nvidia-h100-space) | Four TPUs launched 1 October 2026. One H100 launched November 2025 and ran small models | S |
| L-E31 | [NASA coating studies](https://ntrs.nasa.gov/citations/20010084631) | Ultraviolet and atomic oxygen change radiator absorptance over life | X |

## Not found

Radiation margins in ECSS and ESA debris numbers, RT PolarFire dose figures, cloud statistics for optical ground sites, battery cycle life against depth, relay prices, insurance terms and upset rates for commercial accelerators in orbit.
