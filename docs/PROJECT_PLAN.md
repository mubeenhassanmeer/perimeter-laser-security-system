# Project plan — Coded-Beam Perimeter Security System

## 1. Goal
Protect boundary walls and gates with invisible coded optical beams at the lowest possible cost, while staying **fail-secure**: cut wires, blinded sensors, dead nodes and power loss all raise alarms. Alert by siren, buzzer, phone app, SMS and voice call. First a prototype, then a scalable product with more zones and plug-in installation.

## 2. Sensing decision
**Chosen:** coded, modulated optical beam + passive corner-cube retroreflector (emitter and receiver at the same end).

- Prototype emitter: 650 nm 5 mW laser module (easy alignment).
- Product emitter: 940 nm IR LED + small lens (invisible, eye-safe).
- Receiver: PT334-6C phototransistor (400–1100 nm) at the back of an 8 cm black tube.
- Reflector: 70–80 mm corner cube, returns light at up to ±20° mounting error.
- Detection: 16-bit LFSR pattern at ~1–2 kHz; `signal = mean(ON) − mean(OFF)`.
  - Pattern returned → CLEAR · no pattern > 100 ms → INTRUSION · receiver lit in OFF slots → BLINDED (tamper) · slow fade → WEAK (maintenance).

| Rejected option | Why |
|---|---|
| Ultrasonic | Wide cone, 2–4 m range, wind and temperature drift |
| Reflective IR | 2–30 cm range, sunlight saturates |
| PIR | Area sensor, false alarms outdoors |
| Microwave / mmWave | Sees through walls and street traffic |
| Laser + LDR | Fails unsafe in sunlight, slow, easy to spoof |
| Commercial beam pairs | Too expensive per zone |
| Single long-range LiDAR + mirrors | Expensive, slow at low cost, single point of failure, no zones |
| Vibration sensors | Traffic and wind false alarms |

## 3. Architecture
- **Cable:** one 4-core 0.5 mm² alarm cable per run: +V (13.7 V), GND, DATA_UP (node → hub), DATA_DOWN (hub → nodes).
- **DATA_UP ("bucket brigade"):** UART 38400. The last node starts a frame every 100 ms; each node appends its record and forwards it. Position in frame = zone number. A missing frame from behind sets `BREAK_BEHIND`, locating the cut segment.
- **DATA_DOWN:** UART 9600 broadcast: ARM, DISARM, ENROLL, SET_THRESHOLD, LASER_TEST, TIME_SYNC — each with counter + CMAC.
- **Cut line:** 100 k pull-down at every receiver → continuous break → tamper in < 2 ms.

Frame: `SYNC 0xA5 | COUNT | n × [NODE_ID, STATUS, SIG_A, SIG_B, VBUS, COUNTER, CMAC-32] | CRC-16/CCITT`

Alarm latency target: beam broken → siren < 300 ms.

## 4. Hardware
**Hub:** 19 V adapter → fuse → reverse-polarity diode → LM2596-ADJ (14.15 V charge rail) → OR-ing to 13.7 V bus; 12 V 7 Ah SLA float-charged through a 2.2 Ω limit; LM2596-5.0 and AMS1117-3.3 rails; mains and battery sensing (alert 11.5 V, load shed 10.8 V). ESP32-S3-WROOM-1 with all analog inputs on ADC1. Bus ports with PTC, TVS and ESD protection; local beam driver; siren MOSFET with flyback diode; reed contacts on double end-of-line resistors with ADC windows for short, OK, alarm and cut; A7670 4G modem.

**Node:** reverse protection, TVS, TPS54202 buck to 5 V, XC6206 LDO to 3.3 V, CH32V003F4P6 MCU, two beam channels (AO3400A drivers, PT334-6C inputs), lid tamper switch, SWD programming pads. Prototype nodes may use ESP32-C3 SuperMini boards with the same protocol.

## 5. Firmware
- **Node:** LFSR pattern and synchronous detection per beam; CLEAR / LOST / BLINDED / WEAK states; auto-calibration on arm; bus forwarding; lid tamper, VBUS monitor, watchdog; per-node key for CMAC.
- **Hub:** modes DISARMED, ARMED_AWAY, ARMED_NIGHT, ENTRY_DELAY, ALARM, TAMPER (24 h), FAULT; siren auto-stop; event log; Wi-Fi alerts over MQTT/TLS (Telegram bot for v0); 4G SMS and call fallback; secure boot, flash encryption, signed OTA.
- **App:** v0 Telegram bot → v1 web dashboard → v2 Flutter app (Android first).

## 6. Phases
| Phase | Work | Done when |
|---|---|---|
| 0 | Beam bench test (≈ PKR 1,500) | ≥ 99 % detection within 100 ms at 11 m in sun; no false alarm in 24 h; blinding detected |
| 1 | Protocol library + Python simulator | Unit tests pass; simulator shows enrolment, intrusion, cut, tamper |
| 2 | Node firmware (ESP32-C3) | Two chained nodes on 15 m cable report correctly |
| 3 | Hub firmware | Siren < 300 ms, phone alert < 5 s, cable cut → tamper, mains off → alert |
| 4 | Field install | Zero false alarms over 7 nights; drift < 20 % a week |
| 5 | 4G + battery | Alerts with Wi-Fi and mains off; ≥ 20 h idle |
| 6 | PCBs | All pinouts verified against datasheets; boards pass bring-up |
| 7 | Product | IR emitters, IP65 heads, Hub Lite (16 nodes) / Hub Pro (100+ nodes, 24 V bus), PTA approval |

## 7. Guardrails
1. Fail-secure: missing data, cut line, dead node or blinded sensor = alarm, never silence.
2. No secrets in the repository; credentials are provisioned to device storage only.
3. No open ports, no unsigned updates, no default passwords.
4. Every unverified part or pinout is marked VERIFY until checked.
5. Lasers above eye height; the product uses IR LEDs.
6. Only the sealed adapter touches mains; everything else is low-voltage DC.
