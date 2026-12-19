# Hub, rev A (PCB)

175 x 100 mm, 2 layers. 19 V adapter in, 12 V 7 Ah SLA battery backup, two node ports, siren switch, two reed loops, lid tamper. The ESP32-S3 (DevKitC-1) and the 4G modem board plug into female headers, so no RF part is on this board.

![top](../../docs/images/hub_revA_top.png)
![iso](../../docs/images/hub_revA_iso.png)

## Checks (KiCad 10.0.8, `scripts/build_all.ps1`)

| Check | Result |
|---|---|
| DRC (all severities, schematic parity on) | 0 violations |
| Unconnected items | 0 |
| Schematic parity | 0 differences |
| ERC | 0 violations |
| Routing | 261 tracks, 136 vias, 0 failed nets |

## Circuit

| Block | Parts | Basis |
|---|---|---|
| Input | J1 19 V, F1 PTC 3 A, D8 SMCJ24A TVS, D1 SS54 reverse diode, C1 680 uF | TVS clamp (about 39 V) is below the 45 V absolute maximum of the LM2596 |
| Charger | U1 LM2596S-ADJ, L1 33 uH, D3 SS54, C2 220 uF, R1 1k / R2 10.5k | TI LM2596 SNVS124G, Eq. 5-6: Vout = 1.23 x (1 + R2/R1) = 14.1 V; the battery sees about 13.7 V after D2 |
| Battery / bus rail | J2 battery, F2 PTC 3 A, D2 SS54 from the charger, C3 470 uF | BUS12 is the battery-backed rail |
| 5 V rail | U2 LM2596S-5.0, L2 33 uH, D4 SS54, C5 330 uF | feeds the DevKit and the modem header |
| MCU | U3 ESP32-S3-DevKitC-1 on two 1x22 sockets | pin table from the Espressif user guide (J1/J3) |
| Modem | J10: 5 V, GND, TXD, RXD, PWRKEY (pulled low by Q2) | match to the chosen A7670 board (VERIFY) |
| Ports | F4/F5 PTC 2 A, J5/J6: +V, GND, UP, DN; 220R series and 100k pull-down on each UP | |
| Siren | J7, Q1 AO3400A low side, D5 flyback | 12 V, up to 1 A |
| Inputs | J8/J9 reed loops (10k pull-up, end-of-line 4.7k + 4.7k at the contact), J11 lid tamper, adapter and battery voltage dividers | |

### ESP32-S3 pin use
GPIO17 DN_TX, GPIO18 UP_A_RX, GPIO5 UP_B_RX, GPIO15/16 modem UART, GPIO6 modem PWRKEY, GPIO8 siren, GPIO1/2 reed loops (ADC1), GPIO3 adapter monitor (ADC1), GPIO4 battery monitor (ADC1), GPIO9 tamper, GPIO10/11 LEDs. ADC1 only, so the readings still work with Wi-Fi on.

## Open items (VERIFY before ordering)
* PTC parts (F1, F2, F4, F5): the 2920 footprint is fitted; pick parts with the stated hold current and 30 V rating.
* L1/L2: 33 uH, 3 A or more, 12.5 mm square (Bourns SRP1245A-330M or equal).
* DevKitC-1 header row spacing (25.4 mm) is from memory of the board drawing; check against the Espressif dimensions PDF.
* A7670 module header order depends on the board you buy.
* The 3 A converters are driven near their limit if the siren, modem and 16 nodes all run together; see `simulation/results/hub_power_summary.json`.
* Battery has no reverse-polarity protection.

## Assembly
Through-hole plus big SMD (SMC, TO-263, 2920, 0805): hand-solderable. Gerbers: `fab/PerimeterHub_revA-gerbers.zip`, BOM: `fab/PerimeterHub_revA-BOM.csv`.
