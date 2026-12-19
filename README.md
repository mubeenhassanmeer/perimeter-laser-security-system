# Coded-Beam Perimeter Security System (Laser / IR Theft Protection)

**An invisible fence that knows the difference between an intruder, sunlight and a cut wire.**

A low-cost perimeter alarm for homes, shops, farms and warehouses. Coded optical beams run along walls and gates. Cross a beam, blind a sensor or cut a cable — the system raises the alarm within 300 ms and alerts the owner by siren, app, SMS and phone call.

**Status:** 🚧 In progress · architecture, circuit design and protocol complete · prototype phase next
**Role:** Sole designer — system architecture, electronics, firmware, product plan

---

## The need
- Perimeter intrusion detection is a **USD 15–30 billion market in 2025, growing about 10–12 % a year** ([360iResearch](https://www.marketresearch.com/360iResearch-v4164/Perimeter-Intrusion-Detection-Systems-Technology-42466776), [Mordor Intelligence](https://www.mordorintelligence.com/industry-reports/perimeter-security-market)).
- Burglary remains a top household concern in Pakistan's cities: Lahore police alone recorded **688 burglaries in just the first two months of 2025** ([Express Tribune](https://tribune.com.pk/story/2534151/crime-rate-drops-in-lahore-claims-report)).
- Commercial beam pairs cost too much per zone for most homes. Cheap laser + LDR kits fail in sunlight and are easy to fool. This project targets the gap: **commercial-grade reliability at hobby-kit cost**.

## Use cases
| Who | What it protects |
|---|---|
| Homes | Boundary walls, gates, roof access |
| Shops and offices | Shutters, back walls, rooftops |
| Farms and plots | Long open boundaries |
| Warehouses and yards | Fences, loading gates, storage areas |

## How it works
```
 Mains adapter ─► HUB (ESP32-S3) ◄─ 12 V battery backup
                  │ Port A ──4-core cable──► Node 1 (beams 1+2) ──► Node 2 ──► … (daisy chain)
                  │ Port B ──4-core cable──► Node n
                  │ local beam · siren · door/gate contacts
                  │ 4G modem ─► SMS + voice call      Wi-Fi ─► app alerts
```
- **Coded beam + retroreflector.** Emitter and receiver sit at one end; the far end is a passive reflector — no wiring. The MCU blinks the beam in a pseudo-random pattern and checks the echo (synchronous detection).
- **Four states per beam:** CLEAR · INTRUSION (pattern lost > 100 ms) · BLINDED (light during off-slots = sun or spoofing laser → tamper) · WEAK (slow drift = cleaning reminder, no siren).
- **Fail-secure everywhere.** Cut cable, dead node, opened box or power loss = tamper alarm, never silence.
- **Plug-and-play bus.** Nodes daisy-chain on one 4-core cable. Position in the data frame = zone number. Each record is signed (AES-128 CMAC) and CRC-checked, and a cut segment is located exactly.
- **Alerts:** siren, buzzer, app push (Wi-Fi), SMS and voice call (4G) when Wi-Fi or mains is down.

## Core tech and components
| Block | Parts |
|---|---|
| Hub | ESP32-S3, LM2596 buck stages, 12 V 7 Ah SLA backup, A7670 4G modem, siren driver |
| Beam node | CH32V003 RISC-V MCU (ESP32-C3 for prototype), TPS54202 buck, AO3400A beam drivers |
| Optics | 650 nm laser (prototype) → 940 nm IR LED + lens (product, eye-safe), PT334 phototransistor, 70–80 mm corner-cube reflector |
| Contacts | Reed switches with double end-of-line resistors (detects short and cut) |
| Software | Node and hub firmware (C), Python bus simulator, Telegram bot → web dashboard → Flutter app |

## Budget (Lahore retail, Nov 2026, ±20 %)
| Build | Cost |
|---|---|
| Core detection (hub, 2 nodes, 4 beams) | ≈ PKR 5,000 |
| Minimum working prototype | ≈ PKR 9,000–11,000 |
| Full prototype (4G, battery, siren, enclosures) | ≈ PKR 27,000 |
| PCB version, per system (small batch) | ≈ PKR 7,000–9,000 electronics |

Full parts list: [hardware/bom/BOM_prototype.csv](hardware/bom/BOM_prototype.csv)

## Plan and deliverables
| Phase | Deliverable | Pass criterion |
|---|---|---|
| 0 | Beam bench test | ≥ 99 % detection within 100 ms at 11 m in direct sun; blinding detected |
| 1 | Protocol library + simulator | Unit tests pass; simulator shows intrusion, cut and tamper |
| 2 | Node firmware | Two chained nodes report correctly over 15 m cable |
| 3 | Hub firmware + alerts | Beam break → siren < 300 ms, phone alert < 5 s |
| 4 | Field install + soak test | Zero false alarms over 7 nights |
| 5 | 4G + battery backup | Alerts with Wi-Fi and mains off; ≥ 20 h idle on battery |
| 6 | Custom PCBs (KiCad) | Boards pass bring-up and replace dev boards |
| 7 | Product version | IR emitters, IP65 heads, Lite / Pro hubs, PTA approval |

Details: [docs/PROJECT_PLAN.md](docs/PROJECT_PLAN.md)

## Status
- [x] Sensing technology selected (ultrasonic, PIR, mmWave, LDR, LiDAR evaluated and rejected)
- [x] System architecture, power design, pin maps, bus protocol
- [x] Schematic set rev A (hub, node, field devices)
- [ ] Phase 0 beam bench test
- [ ] Firmware, PCB, field trial

---
*Part of [Muhammad Mubeen Hassan's](https://github.com/mubeenhassanmeer) robotics portfolio.*

## Hardware progress (2026-12-19)
| Item | Status |
|---|---|
| Beam node PCB rev A | routed, DRC 0 / ERC 0 - [hardware/node_revA](hardware/node_revA) |
| Hub PCB rev A | routed, DRC 0 / ERC 0 - [hardware/hub_revA](hardware/hub_revA) |
| Simulation | link budget, coded detection, hub power budget - [simulation](simulation) |
| CAD | hub and node enclosure, assemblies with the PCBs - [cad](cad) |
| Not done | cable glands and gasket in the CAD, post-head optics bracket, firmware, any prototype measurement (several parts are marked VERIFY) |

![beam detection](docs/video/beam_detection.gif)
