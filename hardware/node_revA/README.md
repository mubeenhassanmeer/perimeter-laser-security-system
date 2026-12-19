# Beam node, rev A (PCB)

One node per post. Two beam channels (emitter on an AO3400A low-side switch, PT334-6C phototransistor on the MCU ADC), lid tamper input, bus-voltage monitor, two status LEDs, SWD header. 80 x 44 mm, 2 layers, all SMD parts on the top side, 3.5 mm screw terminals on the four corners.

![top](../../docs/images/node_revA_top.png)
![iso](../../docs/images/node_revA_iso.png)

## Checks (KiCad 10.0.8, run by `scripts/build_all.ps1`)

| Check | Result |
|---|---|
| DRC (all severities, schematic parity on) | 0 violations |
| Unconnected items | 0 |
| Schematic parity | 0 differences |
| ERC | 0 violations |
| Routing | 191 tracks, 71 vias, 0 failed nets |

## Circuit

| Block | Parts | Basis |
|---|---|---|
| Bus in/out | J1 to hub, J2 to next node: +V, GND, UP, DN | UP is the node-to-hub bucket brigade, DN is the hub broadcast |
| Protection | F1 PTC 0.5 A, D1 SS34 reverse diode, D2 SMBJ15A TVS | TVS clamps at 24.4 V, under the 28 V limit of the TPS54202 |
| 5 V rail | U1 TPS54202DDC, L1 15 uH, C5/C6 22 uF, R2 100k / R3 13.3k, C4 75 pF | TI datasheet SLVSD26C Fig. 7-1 and Table 7-2 (5 V, 15 uH, 2 x 22 uF); Vout = 0.596 x (1 + 100k/13.3k) = 5.08 V |
| MCU | U2 CH32V003A4M6 (SOP-16), 100 nF + 10 uF | WCH datasheet V1.1: VDD 2.7-5.5 V (1.4.3, Fig. 3-1), so it runs from the 5 V rail |
| Beam A / B | Q1/Q2 AO3400A, 100R gate, 100k pull-down, R13/R14 emitter resistor, R15/R16 4.7k detector pull-up | AOS AO3400A datasheet |
| Monitors | R17/R18 100k/22k bus divider (13.7 V -> 2.5 V), R19 tamper pull-up | |

### MCU pin map (SOP-16, WCH Table 2-1)

PC1 LED_R, PC2 DN_RX (software UART), PC3 EMIT_A (TIM1_CH3), PC4 EMIT_B (TIM1_CH4), PC6 LED_G, PC7 spare, PD1 SWIO, PD4 DET_A (ADC7), PD5 UP_TX (USART), PD6 UP_RX (USART), PD7 NRST, PA1 DET_B (ADC1), PA2 VBUS_MON (ADC0), PC0 TAMPER.

## Changes from the first plan, and why

* **SOP-16 CH32V003A4M6 instead of TSSOP-20 F4P6.** Same die and peripherals; enough pins for this board and 1.27 mm pitch, so it can be hand-soldered.
* **XC6206 3.3 V regulator removed.** The MCU is rated 2.7-5.5 V, so it is fed from the 5 V rail directly.
* **Laser emitter by default.** The link-budget simulation (`simulation/`) shows a bare 940 nm LED with a 40 mm collimator gives about 1.7 mV at 5 m and under 1 mV at 10 m, below the ADC resolution. The 650 nm 5 mW laser module still gives about 31 mV at 20 m. R13/R14 are 0R for a laser module with its own resistor (KY-008); fit 33R only if a bare LED is used with proper optics.
* **Cut detector cable reads as dark.** The 4.7k pull-up pulls DET high when the cable is cut, which is the same as a blocked beam, so a cut raises INTRUSION (fails safe). The 100k pull-down from the first plan is not needed with this topology.

## Datasheets and open items

| Part | Datasheet in `hardware/datasheets` | Status |
|---|---|---|
| TPS54202 | TI_TPS54202.pdf | verified (pinout, divider, L, C values) |
| CH32V003 | WCH_CH32V003.pdf | verified (pinout, supply range) |
| AO3400A | AOS_AO3400A.pdf | verified |
| PT334-6C | Everlight_PT334-6B_sibling.pdf | **VERIFY**: the 6C sheet could not be fetched; this is the -6B sibling. Measure the real collector current on the first board |
| L1 15 uH | not fetched | **VERIFY**: any 15 uH, saturation above 2 A, 6 x 6 mm (Bourns SRN6045TA-150M or equal) |
| SS34, SMBJ15A, MF-MSMF050 | links in the schematic | standard parts, values from the manufacturer pages |

## Assembly

All 39 SMD parts are on the top side; the smallest pitch is 1.27 mm (SOP-16) and the smallest passive is 0805, so the board can be hand-soldered with a fine tip. Order the PCB bare (Gerbers in `fab/PerimeterNode_revA-gerbers.zip`), the BOM is in `fab/PerimeterNode_revA-BOM.csv`, the pick-and-place file is `fab/PerimeterNode_revA-top-pos.csv`.

## Rebuild

```powershell
powershell -File scripts\build_all.ps1
```
Needs KiCad 10 (its Python), numpy. `scripts/design.py` is the single source for the schematic and the board.
