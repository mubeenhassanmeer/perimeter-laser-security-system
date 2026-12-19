"""Perimeter beam node, rev A - single source of truth (PCB + schematic).

One node sits at the head of each post. It drives two beam channels (IR emitter on an
AO3400A low-side switch, PT334-6C phototransistor read on the MCU ADC), reads a lid
tamper switch and the bus voltage, and forwards the bus (+V, GND, DATA_UP, DATA_DOWN).

Datasheets (hardware/datasheets): TI TPS54202 (SLVSD26C), WCH CH32V003 (V1.1), AOS AO3400A,
Everlight PT334 family, Bourns MF-MSMF, Vishay SS34, Littelfuse SMBJ.
MCU: CH32V003A4M6 (SOP-16, 1.27 mm pitch) instead of the TSSOP-20 F4P6 named in the first
plan: same die, enough I/O for this board, and it can be soldered by hand.
The first plan also listed an XC6206 3.3 V regulator. The CH32V003 runs from 2.7-5.5 V
(datasheet 1.4.3 and Fig. 3-1), so it runs straight from the 5 V rail and the LDO is gone.

Coordinates: mm, origin top-left of the board seen from the top, +y down. All SMD parts on F.
"""

PROJECT = "PerimeterNode_revA"
FPLIB = "PerimeterNode_revA"
REV = "A"
BOARD_W, BOARD_H = 80.0, 44.0
CORNER_R = 2.0

BUS_P, BUS_W = "BUS_V", 1.0

# CH32V003A4M6, SOP-16 (datasheet Table 2-1, SOP16 column)
MCU_PINS = {
    "1": "LED_R", "2": "DN_RX", "3": "EMIT_A_G", "4": "EMIT_B_G", "5": "LED_G",
    "7": "SWIO", "8": "DET_A", "9": "UP_TX", "10": "UP_RX", "11": "NRST",
    "12": "DET_B", "13": "VBUS_MON", "14": "GND", "15": "+5V", "16": "TAMPER",
}
MCU_NC = {"6": "PC7"}

FP_R = "Resistor_SMD:R_0805_2012Metric"
FP_R12 = "Resistor_SMD:R_1206_3216Metric"
FP_C = "Capacitor_SMD:C_0805_2012Metric"
FP_C12 = "Capacitor_SMD:C_1206_3216Metric"
FP_J4 = "Connector_Phoenix_MC:PhoenixContact_MC_1,5_4-G-3.5_1x04_P3.50mm_Horizontal"
PHX = "Phoenix MC 1,5/4-G-3,5 (1844236) 8 A; plug MC 1,5/4-ST-3,5 (1840382)"

# (ref, footprint, value, side, rot, (x, y), {pad: net}, description)
PARTS = [
    # ---------------------------------------------------------------- field connectors
    ("J1", FP_J4, "TO HUB", "F", 270, (8.54, 4.5),
     {"1": BUS_P, "2": "GND", "3": "UP_OUT", "4": "DN"}, PHX + ". Top to bottom: +V, GND, UP, DN"),
    ("J2", FP_J4, "TO NEXT NODE", "F", 90, (71.46, 15.0),
     {"4": BUS_P, "3": "GND", "2": "UP_IN", "1": "DN"}, PHX + ". Top to bottom: +V, GND, UP, DN"),
    ("J3", FP_J4, "BEAM A", "F", 90, (71.46, 39.5),
     {"4": "EMIT_A_A", "3": "EMIT_A_K", "2": "DET_A", "1": "GND"}, PHX + ". Emitter anode, emitter cathode, detector, GND"),
    ("J4", FP_J4, "BEAM B", "F", 270, (8.54, 29.0),
     {"1": "EMIT_B_A", "2": "EMIT_B_K", "3": "DET_B", "4": "GND"}, PHX + ". Emitter anode, emitter cathode, detector, GND"),
    ("J5", "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical", "LID TAMPER", "F", 90, (57.5, 41.2),
     {"1": "TAMPER", "2": "GND"}, "Lid switch, normally closed to GND when the lid is on"),
    ("J6", "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical", "SWD", "F", 90, (18.5, 40.8),
     {"1": "SWIO", "2": "NRST", "3": "GND"}, "WCH-LinkE programming header. Power the node from the bus while programming"),
    # ---------------------------------------------------------------- input protection
    ("F1", "Fuse:Fuse_1812_4532Metric", "MF-MSMF050", "F", 0, (19.0, 10.5), {"1": BUS_P, "2": "VIN_F"},
     "PTC 0.5 A hold / 1.0 A trip, 30 V"),
    ("D1", "Diode_SMD:D_SMA", "SS34", "F", 180, (28.5, 10.5), {"1": "VIN", "2": "VIN_F"},
     "Reverse-polarity Schottky 40 V 3 A"),
    ("D2", "Diode_SMD:D_SMB", "SMBJ15A", "F", 0, (38.5, 10.5), {"1": "VIN", "2": "GND"},
     "Unidirectional TVS 15 V stand-off, 24.4 V clamp (below the 28 V limit of the TPS54202)"),
    ("C1", FP_C12, "10uF 35V", "F", 0, (47.5, 10.5), {"1": "VIN", "2": "GND"}, "X7R, buck input bulk"),
    ("C2", FP_C, "100nF 50V", "F", 90, (24.0, 22.0), {"1": "VIN", "2": "GND"}, "X7R, buck input high frequency"),
    # ---------------------------------------------------------------- 5 V buck (TI reference design Fig. 7-1)
    ("U1", "Package_TO_SOT_SMD:SOT-23-6", "TPS54202DDC", "F", 0, (30.0, 21.0),
     {"1": "GND", "2": "SW", "3": "VIN", "4": "FB", "6": "BOOT"}, "TI TPS54202DDC 4.5-28 V 2 A step-down, 500 kHz"),
    ("C3", FP_C, "100nF", "F", 0, (30.0, 16.5), {"1": "BOOT", "2": "SW"}, "Bootstrap capacitor, 0.1 uF per datasheet"),
    ("L1", "Inductor_SMD:L_Bourns_SRN6045TA", "15uH", "F", 0, (43.5, 22.0), {"1": "SW", "2": "+5V"},
     "15 uH per datasheet Table 7-2 for 5 V; Bourns SRN6045TA-150M or equivalent, saturation current above 2 A (VERIFY)"),
    ("C5", FP_C, "22uF 10V", "F", 90, (51.5, 18.0), {"1": "+5V", "2": "GND"}, "X7R, buck output"),
    ("C6", FP_C, "22uF 10V", "F", 90, (51.5, 24.0), {"1": "+5V", "2": "GND"}, "X7R, buck output"),
    ("R1", FP_R, "49.9R", "F", 90, (27.0, 27.5), {"1": "+5V", "2": "FB_IN"}, "Loop-break resistor from the TI reference design"),
    ("R2", FP_R, "100k", "F", 90, (30.0, 27.5), {"1": "FB_IN", "2": "FB"}, "Feedback divider top, 1 %"),
    ("R3", FP_R, "13.3k", "F", 90, (33.0, 27.5), {"1": "FB", "2": "GND"}, "Feedback divider bottom, 1 % -> 5.08 V"),
    ("C4", FP_C, "75pF", "F", 90, (36.0, 27.5), {"1": "FB_IN", "2": "FB"}, "Feed-forward capacitor, TI Table 7-2"),
    # ---------------------------------------------------------------- MCU
    ("U2", "Package_SO:SOIC-16_3.9x9.9mm_P1.27mm", "CH32V003A4M6", "F", 90, (45.0, 36.0),
     {k: v for k, v in MCU_PINS.items()}, "WCH CH32V003A4M6 RISC-V MCU, 48 MHz, 16 KB flash, SOP-16, 2.7-5.5 V"),
    ("C7", FP_C, "100nF", "F", 0, (53.0, 33.0), {"1": "+5V", "2": "GND"}, "VDD decoupling per datasheet Fig. 3-1"),
    ("C8", FP_C, "10uF 10V", "F", 0, (53.0, 36.5), {"1": "+5V", "2": "GND"}, "VDD bulk"),
    # ---------------------------------------------------------------- bus lines
    ("R4", FP_R, "220R", "F", 0, (16.0, 21.0), {"1": "UP_TX", "2": "UP_OUT"}, "Series resistor, UP line to hub side"),
    ("R5", FP_R, "100k", "F", 0, (64.5, 11.5), {"1": "UP_IN", "2": "GND"}, "Pull-down: a cut or missing UP line reads low"),
    ("R6", FP_R, "220R", "F", 0, (64.5, 15.0), {"1": "UP_IN", "2": "UP_RX"}, "Series resistor, UP line from next node"),
    ("R7", FP_R, "100k", "F", 90, (13.0, 24.0), {"1": "DN", "2": "GND"}, "Pull-down on the DOWN line"),
    ("R8", FP_R, "220R", "F", 0, (16.0, 18.0), {"1": "DN", "2": "DN_RX"}, "Series resistor, DOWN line into the MCU"),
    # ---------------------------------------------------------------- beam channels
    ("Q1", "Package_TO_SOT_SMD:SOT-23", "AO3400A", "F", 0, (62.0, 29.5), {"1": "EMIT_A_G", "2": "GND", "3": "EMIT_A_K"},
     "AOS AO3400A 30 V 5.7 A N-MOSFET, Vgs(th) 1.45 V typ: emitter A low-side switch"),
    ("R9", FP_R, "100R", "F", 0, (62.0, 33.5), {"1": "EMIT_A_G", "2": "EMIT_A_G_MCU"}, "Gate series resistor"),
    ("R11", FP_R, "100k", "F", 0, (62.0, 36.5), {"1": "EMIT_A_G", "2": "GND"}, "Gate pull-down: emitter off in reset"),
    ("R13", FP_R12, "0R", "F", 0, (64.0, 25.0), {"1": "+5V", "2": "EMIT_A_A"},
     "Emitter series resistor. 0R for a laser module that has its own resistor (KY-008); 33R for a bare IR LED, about 110 mA pulsed (needs collimating optics, see simulation)"),
    ("R15", FP_R, "4.7k", "F", 0, (56.5, 29.0), {"1": "+5V", "2": "DET_A"}, "PT334 collector pull-up"),
    ("Q2", "Package_TO_SOT_SMD:SOT-23", "AO3400A", "F", 0, (18.0, 32.5), {"1": "EMIT_B_G", "2": "GND", "3": "EMIT_B_K"},
     "AOS AO3400A: emitter B low-side switch"),
    ("R10", FP_R, "100R", "F", 0, (18.0, 36.5), {"1": "EMIT_B_G", "2": "EMIT_B_G_MCU"}, "Gate series resistor"),
    ("R12", FP_R, "100k", "F", 0, (22.0, 36.5), {"1": "EMIT_B_G", "2": "GND"}, "Gate pull-down: emitter off in reset"),
    ("R14", FP_R12, "0R", "F", 0, (20.0, 28.5), {"1": "+5V", "2": "EMIT_B_A"}, "Emitter series resistor, see R13"),
    ("R16", FP_R, "4.7k", "F", 0, (24.0, 33.0), {"1": "+5V", "2": "DET_B"}, "PT334 collector pull-up"),
    # ---------------------------------------------------------------- monitors and indicators
    ("R17", FP_R, "100k", "F", 90, (35.5, 34.0), {"1": "VIN", "2": "VBUS_MON"}, "Bus voltage divider, top"),
    ("R18", FP_R, "22k", "F", 90, (32.5, 34.0), {"1": "VBUS_MON", "2": "GND"}, "Bus voltage divider, bottom: 13.7 V -> 2.5 V, 24 V -> 4.3 V"),
    ("R19", FP_R, "10k", "F", 0, (53.0, 41.2), {"1": "TAMPER", "2": "+5V"}, "Tamper input pull-up"),
    ("D3", "LED_SMD:LED_0805_2012Metric", "GREEN", "F", 0, (31.5, 41.4), {"1": "GND", "2": "LED_G_A"}, "Heartbeat LED"),
    ("R20", FP_R, "1k", "F", 0, (35.5, 41.4), {"1": "LED_G_A", "2": "LED_G"}, "LED current about 2 mA"),
    ("D4", "LED_SMD:LED_0805_2012Metric", "RED", "F", 0, (31.5, 38.8), {"1": "GND", "2": "LED_R_A"}, "Alarm / fault LED"),
    ("R21", FP_R, "1k", "F", 0, (35.5, 38.8), {"1": "LED_R_A", "2": "LED_R"}, "LED current about 2 mA"),
    # ---------------------------------------------------------------- mechanics
    ("H1", "MountingHole:MountingHole_3.2mm_M3", "M3", "F", 0, (3.5, 22.0), {}, "M3"),
    ("H2", "MountingHole:MountingHole_3.2mm_M3", "M3", "F", 0, (76.5, 22.0), {}, "M3"),
    ("H3", "MountingHole:MountingHole_3.2mm_M3", "M3", "F", 0, (47.0, 3.5), {}, "M3"),
]

# MCU outputs go to the gate resistors by net name
for _i, _p in enumerate(PARTS):
    if _p[0] == "U2":
        pm = dict(_p[6])
        pm["3"] = "EMIT_A_G_MCU"
        pm["4"] = "EMIT_B_G_MCU"
        PARTS[_i] = _p[:6] + (pm,) + _p[7:]

NET_WIDTH = {BUS_P: 1.0, "GND": 1.0, "VIN_F": 0.8, "VIN": 0.8, "SW": 0.6, "+5V": 0.6,
             "EMIT_A_A": 0.5, "EMIT_A_K": 0.5, "EMIT_B_A": 0.5, "EMIT_B_K": 0.5}
CLEARANCE = 0.2

ROUTE_ORDER = [BUS_P, "VIN_F", "VIN", "SW", "+5V", "BOOT", "FB", "FB_IN",
               "EMIT_A_A", "EMIT_A_K", "EMIT_B_A", "EMIT_B_K",
               "DET_A", "DET_B", "UP_IN", "UP_OUT", "DN", "UP_TX", "UP_RX", "DN_RX",
               "EMIT_A_G", "EMIT_B_G", "EMIT_A_G_MCU", "EMIT_B_G_MCU", "VBUS_MON", "TAMPER",
               "SWIO", "NRST", "LED_R", "LED_R_A", "LED_G", "LED_G_A"]

# kept for route.py compatibility: no hand-drawn bus copy on this board
BUS_WIDTH = 1.0
GND_BUS, GND_BUS_VIAS, P12_COPY, P12_VIAS = [], [], [], []
GND_LOCAL_PADS = [("J1", "2"), ("J2", "3"), ("J3", "1"), ("J4", "4"), ("J5", "2"), ("J6", "3"), ("U1", "1"), ("U2", "14")]








EXTRA_GND_VIAS = [(43.18, 32.77)]   # U2 pin 14 sits between two signal pins; its via goes straight above the pad


