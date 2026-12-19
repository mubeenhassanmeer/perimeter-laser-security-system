"""Perimeter hub, rev A - single source of truth (PCB + schematic).

19 V adapter -> LM2596-ADJ charger (about 13.7 V at the battery) -> 12 V 7 Ah SLA battery / bus rail
-> LM2596-5.0 -> ESP32-S3-DevKitC-1 (plug-in) and the 4G modem module (plug-in).
Bus rail feeds two node ports (each with its own PTC), the siren switch and the 5 V converter.

Datasheets (hardware/datasheets): TI LM2596 SNVS124G, Espressif ESP32-S3-DevKitC-1 user guide (header block),
AOS AO3400A, Vishay SS54/SS34, Bourns MF-SM / MF-MSMF.
Coordinates: mm, origin top-left seen from the top, +y down. SMD and THT parts all on the top side.
"""

PROJECT = "PerimeterHub_revA"
FPLIB = "PerimeterHub_revA"
REV = "A"
BOARD_W, BOARD_H = 175.0, 100.0
CORNER_R = 2.0

BUS12 = "BUS12"      # battery-backed 12 V rail

# ESP32-S3-DevKitC-1 header block (Espressif user guide): J1 pads 1-22, J3 pads 23-44
DK_J1 = ["3V3", "3V3", "RST", "4", "5", "6", "7", "15", "16", "17", "18", "8", "3", "46", "9", "10", "11", "12",
         "13", "14", "5V", "G"]
DK_J3 = ["G", "TX", "RX", "1", "2", "42", "41", "40", "39", "38", "37", "36", "35", "0", "45", "48", "47", "21",
         "20", "19", "G", "G"]
DK_USE = {   # header name -> net
    "3V3": "+3V3", "5V": "+5V", "G": "GND",
    "17": "DN_TX", "18": "UP_A_RX", "5": "UP_B_RX",
    "15": "MDM_TX", "16": "MDM_RX", "6": "MDM_PWR", "8": "SIREN",
    "1": "REED1", "2": "REED2", "3": "VDC_MON", "4": "VBAT_MON",
    "9": "TAMPER", "10": "LED_G", "11": "LED_R",
}


def dk_nets():
    nets = {}
    for i, n in enumerate(DK_J1):
        nets[str(i + 1)] = DK_USE.get(n)
    for i, n in enumerate(DK_J3):
        nets[str(23 + i)] = DK_USE.get(n)
    return {k: v for k, v in nets.items() if v}


DK_NAMES = {str(i + 1): n for i, n in enumerate(DK_J1)}
DK_NAMES.update({str(23 + i): n for i, n in enumerate(DK_J3)})

FP_R = "Resistor_SMD:R_0805_2012Metric"
FP_C = "Capacitor_SMD:C_0805_2012Metric"
FP_MC4 = "Connector_Phoenix_MC:PhoenixContact_MC_1,5_4-G-3.5_1x04_P3.50mm_Horizontal"
FP_MC2 = "Connector_Phoenix_MC:PhoenixContact_MC_1,5_2-G-3.5_1x02_P3.50mm_Horizontal"
FP_MSTB2 = "Connector_Phoenix_MSTB:PhoenixContact_MSTBA_2,5_2-G-5,08_1x02_P5.08mm_Horizontal"
FP_TO263 = "Package_TO_SOT_SMD:TO-263-5_TabPin3"
FP_L = "Inductor_SMD:L_Bourns_SRP1245A"
FP_CP10 = "Capacitor_THT:CP_Radial_D10.0mm_P5.00mm"
FP_CP8 = "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm"
FP_PTC = "Fuse:Fuse_2920_7451Metric"
FP_SMC = "Diode_SMD:D_SMC"
FP_SMA = "Diode_SMD:D_SMA"
FP_SOT = "Package_TO_SOT_SMD:SOT-23"
FP_LED = "LED_SMD:LED_0805_2012Metric"
FP_H1 = "Connector_PinHeader_2.54mm:PinHeader_1x0%d_P2.54mm_Vertical"

# (ref, footprint, value, side, rot, (x, y), {pad: net}, description)
PARTS = [
    # ---------------------------------------------------------------- supply input and charger
    ("J1", FP_MSTB2, "DC IN 19V", "F", 270, (11.0, 26.0), {"1": "DC_IN", "2": "GND"},
     "Phoenix MSTBA 2,5/2-G-5,08, 19 V adapter input (adapter 19 V 3.42 A). Pin 1 = +"),
    ("F1", FP_PTC, "PTC 3A", "F", 0, (28.0, 25.0), {"1": "DC_IN", "2": "VDC_F"},
     "Resettable fuse 3 A hold, 2920, 30 V or more (VERIFY exact part, e.g. Bourns MF-SM series)"),
    ("D8", FP_SMC, "SMCJ24A", "F", 0, (46.0, 25.0), {"1": "VDC", "2": "GND"},
     "TVS 24 V stand-off, about 39 V clamp, under the 45 V absolute maximum of the LM2596"),
    ("D1", FP_SMC, "SS54", "F", 180, (28.0, 38.0), {"1": "VDC", "2": "VDC_F"}, "Reverse-polarity Schottky 40 V 5 A"),
    ("C1", FP_CP10, "680uF 35V", "F", 0, (40.0, 40.0), {"1": "VDC", "2": "GND"}, "Input capacitor, LM2596 datasheet 680 uF"),
    ("U1", FP_TO263, "LM2596S-ADJ", "F", 0, (62.0, 32.0), {"1": "VDC", "2": "SW1", "3": "GND", "4": "FB1", "5": "GND"},
     "TI LM2596 adjustable, 3 A, 150 kHz, TO-263-5. ON/OFF tied to GND = on"),
    ("L1", FP_L, "33uH 3A", "F", 0, (80.0, 32.0), {"1": "SW1", "2": "CHG"}, "33 uH, rated 3 A or more (Bourns SRP1245A-330M or equal, VERIFY)"),
    ("D3", FP_SMC, "SS54", "F", 90, (70.0, 44.0), {"1": "SW1", "2": "GND"}, "Catch Schottky, 40 V 5 A"),
    ("C2", FP_CP10, "220uF 35V", "F", 0, (90.0, 40.0), {"1": "CHG", "2": "GND"}, "Output capacitor, LM2596 datasheet 220 uF"),
    ("R1", FP_R, "1k", "F", 90, (62.0, 46.0), {"1": "FB1", "2": "GND"}, "Feedback R1 = 1 kOhm, 1 %"),
    ("R2", FP_R, "10.5k", "F", 90, (66.0, 52.0), {"1": "CHG", "2": "FB1"},
     "R2 = R1 (Vout/1.23 - 1) = 10.5k -> 14.1 V charge rail; 13.7 V at the battery through D2 (datasheet Eq. 5, 6)"),
    ("D2", FP_SMC, "SS54", "F", 0, (107.0, 44.0), {"1": BUS12, "2": "CHG"}, "Charge diode into the battery rail, stops the battery driving the charger"),
    # ---------------------------------------------------------------- battery and bus rail
    ("J2", FP_MSTB2, "BATTERY 12V", "F", 270, (11.0, 66.0), {"1": "BATT_P", "2": "GND"},
     "Phoenix MSTBA 2,5/2-G-5,08, 12 V 7 Ah SLA battery. Pin 1 = +. No reverse protection: observe polarity"),
    ("F2", FP_PTC, "PTC 3A", "F", 0, (28.0, 66.0), {"1": "BATT_P", "2": BUS12}, "Battery fuse, 3 A hold (VERIFY exact part)"),
    ("C3", FP_CP10, "470uF 25V", "F", 0, (42.0, 66.0), {"1": BUS12, "2": "GND"}, "Bus rail bulk capacitor"),
    ("C7", FP_C, "100nF", "F", 0, (52.0, 66.0), {"1": BUS12, "2": "GND"}, "Bus rail high frequency"),
    # ---------------------------------------------------------------- 5 V rail
    ("U2", FP_TO263, "LM2596S-5.0", "F", 0, (68.0, 80.0), {"1": BUS12, "2": "SW2", "3": "GND", "4": "+5V", "5": "GND"},
     "TI LM2596 fixed 5 V, 3 A. ON/OFF tied to GND"),
    ("L2", FP_L, "33uH 3A", "F", 0, (88.0, 80.0), {"1": "SW2", "2": "+5V"}, "33 uH, rated 3 A or more (VERIFY)"),
    ("D4", FP_SMC, "SS54", "F", 90, (78.0, 92.5), {"1": "SW2", "2": "GND"}, "Catch Schottky"),
    ("C5", FP_CP10, "330uF 16V", "F", 0, (102.0, 85.0), {"1": "+5V", "2": "GND"}, "5 V output capacitor (modem bursts)"),
    ("C4", FP_C, "100nF", "F", 0, (112.0, 80.0), {"1": "+5V", "2": "GND"}, "5 V high frequency"),
    # ---------------------------------------------------------------- ESP32-S3 DevKitC-1 and modem
    ("U3", FPLIB + ":DevKitC1_Socket", "ESP32-S3-DevKitC-1", "F", 90, (95.0, 31.0), dk_nets(),
     "Espressif ESP32-S3-DevKitC-1 (WROOM-1) on two 1x22 female headers; powered from +5V"),
    ("J10", FP_H1 % 5, "4G MODEM", "F", 0, (130.0, 75.0),
     {"1": "+5V", "2": "GND", "3": "MDM_RX", "4": "MDM_TX", "5": "MDM_PWRKEY"},
     "Header for the A7670 4G module board: 5 V, GND, module TXD to ESP RX, module RXD from ESP TX, PWRKEY (pulled low through Q2). Match to the chosen module (VERIFY)"),
    ("Q2", FP_SOT, "AO3400A", "F", 0, (122.0, 90.0), {"1": "MDM_PWR_G", "2": "GND", "3": "MDM_PWRKEY"}, "Pulls the modem PWRKEY low"),
    ("R10", FP_R, "1k", "F", 0, (122.0, 94.0), {"1": "MDM_PWR_G", "2": "MDM_PWR"}, "Gate resistor"),
    ("R11", FP_R, "100k", "F", 0, (116.0, 94.0), {"1": "MDM_PWR_G", "2": "GND"}, "Gate pull-down"),
    # ---------------------------------------------------------------- bus ports
    ("F4", FP_PTC, "PTC 2A", "F", 0, (122.0, 55.0), {"1": BUS12, "2": "BUS_A"}, "Port A protection, 2 A hold (VERIFY)"),
    ("F5", FP_PTC, "PTC 2A", "F", 0, (122.0, 63.0), {"1": BUS12, "2": "BUS_B"}, "Port B protection, 2 A hold (VERIFY)"),
    ("J5", FP_MC4, "PORT A", "F", 90, (166.3, 17.0), {"1": "BUS_A", "2": "GND", "3": "UP_A", "4": "DN"},
     "Phoenix MC 1,5/4-G-3,5. +V, GND, UP, DN"),
    ("J6", FP_MC4, "PORT B", "F", 90, (166.3, 39.0), {"1": "BUS_B", "2": "GND", "3": "UP_B", "4": "DN"},
     "Phoenix MC 1,5/4-G-3,5. +V, GND, UP, DN"),
    ("R3", FP_R, "220R", "F", 0, (157.0, 46.0), {"1": "DN_TX", "2": "DN"}, "DOWN line series resistor"),
    ("R4", FP_R, "220R", "F", 0, (157.0, 50.0), {"1": "UP_A", "2": "UP_A_RX"}, "UP A series resistor"),
    ("R5", FP_R, "100k", "F", 0, (157.0, 54.0), {"1": "UP_A", "2": "GND"}, "UP A pull-down: a cut or missing line reads low"),
    ("R6", FP_R, "220R", "F", 0, (157.0, 58.0), {"1": "UP_B", "2": "UP_B_RX"}, "UP B series resistor"),
    ("R7", FP_R, "100k", "F", 0, (157.0, 62.0), {"1": "UP_B", "2": "GND"}, "UP B pull-down"),
    # ---------------------------------------------------------------- siren and inputs
    ("J7", FP_MC2, "SIREN 12V", "F", 90, (166.3, 69.0), {"1": BUS12, "2": "SIREN_K"}, "Phoenix MC 1,5/2-G-3,5, 12 V siren, up to 1 A"),
    ("Q1", FP_SOT, "AO3400A", "F", 0, (134.0, 88.0), {"1": "SIREN_G", "2": "GND", "3": "SIREN_K"}, "Siren low-side switch, AOS AO3400A 30 V 5.7 A"),
    ("R8", FP_R, "100R", "F", 0, (134.0, 92.0), {"1": "SIREN_G", "2": "SIREN"}, "Gate resistor"),
    ("R9", FP_R, "100k", "F", 0, (128.0, 92.0), {"1": "SIREN_G", "2": "GND"}, "Gate pull-down: siren off in reset"),
    ("D5", FP_SMA, "SS34", "F", 0, (157.0, 80.0), {"1": BUS12, "2": "SIREN_K"}, "Flyback diode across the siren"),
    ("J8", FP_MC2, "REED 1", "F", 90, (166.3, 80.0), {"1": "REED1", "2": "GND"},
     "Reed loop 1, end-of-line 4.7k across the contact plus 4.7k in series: closed 1.1 V, open 1.6 V, cut 3.3 V, short 0 V"),
    ("J9", FP_MC2, "REED 2", "F", 90, (166.3, 91.0), {"1": "REED2", "2": "GND"}, "Reed loop 2, same end-of-line as loop 1"),
    ("R12", FP_R, "10k", "F", 0, (157.0, 66.0), {"1": "+3V3", "2": "REED1"}, "Reed 1 loop pull-up"),
    ("R13", FP_R, "10k", "F", 0, (157.0, 70.0), {"1": "+3V3", "2": "REED2"}, "Reed 2 loop pull-up"),
    # ---------------------------------------------------------------- monitors and indicators
    ("R14", FP_R, "100k", "F", 90, (96.0, 55.0), {"1": "VDC", "2": "VDC_MON"}, "Adapter voltage divider top"),
    ("R15", FP_R, "13k", "F", 90, (99.0, 55.0), {"1": "VDC_MON", "2": "GND"}, "Divider bottom: 19 V -> 2.1 V, 24 V -> 2.8 V"),
    ("R16", FP_R, "100k", "F", 90, (104.0, 55.0), {"1": BUS12, "2": "VBAT_MON"}, "Battery voltage divider top"),
    ("R17", FP_R, "22k", "F", 90, (107.0, 55.0), {"1": "VBAT_MON", "2": "GND"}, "Divider bottom: 13.7 V -> 2.5 V, 15 V -> 2.8 V"),
    ("C8", FP_C, "100nF", "F", 90, (110.0, 62.0), {"1": "VDC_MON", "2": "GND"}, "ADC filter"),
    ("C9", FP_C, "100nF", "F", 90, (113.0, 62.0), {"1": "VBAT_MON", "2": "GND"}, "ADC filter"),
    ("J11", FP_H1 % 2, "LID TAMPER", "F", 0, (100.0, 95.0), {"1": "TAMPER", "2": "GND"}, "Lid switch, closed to GND when the lid is on"),
    ("R18", FP_R, "10k", "F", 0, (104.0, 94.0), {"1": "TAMPER", "2": "+3V3"}, "Tamper pull-up"),
    ("D6", FP_LED, "GREEN", "F", 0, (92.0, 94.0), {"1": "GND", "2": "LED_G_A"}, "Power OK LED"),
    ("R19", FP_R, "1k", "F", 0, (86.0, 94.0), {"1": "LED_G_A", "2": "LED_G"}, "About 1 mA"),
    ("D7", FP_LED, "RED", "F", 0, (92.0, 97.0), {"1": "GND", "2": "LED_R_A"}, "Alarm / fault LED"),
    ("R20", FP_R, "1k", "F", 0, (86.0, 97.0), {"1": "LED_R_A", "2": "LED_R"}, "About 1 mA"),
    # ---------------------------------------------------------------- mechanics
    ("H1", "MountingHole:MountingHole_3.2mm_M3", "M3", "F", 0, (3.5, 3.5), {}, "M3"),
    ("H2", "MountingHole:MountingHole_3.2mm_M3", "M3", "F", 0, (160.0, 3.5), {}, "M3"),
    ("H3", "MountingHole:MountingHole_3.2mm_M3", "M3", "F", 0, (3.5, 96.5), {}, "M3"),
    ("H4", "MountingHole:MountingHole_3.2mm_M3", "M3", "F", 0, (160.0, 96.5), {}, "M3"),
]

NET_WIDTH = {"DC_IN": 2.0, "VDC_F": 2.0, "VDC": 2.0, "SW1": 1.0, "CHG": 1.5, "BATT_P": 2.0, BUS12: 2.0,
             "SW2": 1.0, "+5V": 1.5, "BUS_A": 1.0, "BUS_B": 1.0, "SIREN_K": 1.0, "GND": 2.0, "+3V3": 0.5}
CLEARANCE = 0.2

ROUTE_ORDER = ["DC_IN", "VDC_F", "VDC", "SW1", "CHG", "BATT_P", BUS12, "SW2", "+5V", "BUS_A", "BUS_B",
               "SIREN_K", "FB1", "+3V3", "DN", "UP_A", "UP_B", "DN_TX", "UP_A_RX", "UP_B_RX",
               "MDM_TX", "MDM_RX", "MDM_PWRKEY", "MDM_PWR", "MDM_PWR_G", "SIREN", "SIREN_G",
               "REED1", "REED2", "VDC_MON", "VBAT_MON", "TAMPER", "LED_R", "LED_G", "LED_R_A", "LED_G_A"]

BUS_WIDTH = 1.0
GND_BUS, GND_BUS_VIAS, P12_COPY, P12_VIAS = [], [], [], []
GND_LOCAL_PADS = [("J1", "2"), ("J2", "2"), ("J5", "2"), ("J6", "2"), ("J7", "2"), ("U1", "3"), ("U2", "3")]
EXTRA_GND_VIAS = []
