import re
p = "gen_sch.py"
t = open(p, encoding="utf-8-sig").read()
t = t.replace('PLIB = "PerimeterNode_revA"', 'PLIB = "PerimeterHub_revA"')
t = t.replace('"perimeter-node-reva-root"', '"perimeter-hub-reva-root"')
t = t.replace('POWER_NETS = {"GND": "GND", "+5V": "+5V"}', 'POWER_NETS = {"GND": "GND", "+5V": "+5V", "+3V3": "+3V3"}')
# datasheets
i = t.index("DATASHEETS = {"); j = t.index("}\n", i) + 2
t = t[:i] + '''DATASHEETS = {
    "U1": "hardware/datasheets/TI_LM2596.pdf", "U2": "hardware/datasheets/TI_LM2596.pdf",
    "Q1": "hardware/datasheets/AOS_AO3400A.pdf", "Q2": "hardware/datasheets/AOS_AO3400A.pdf",
    "U3": "https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32s3/esp32-s3-devkitc-1/user_guide_v1.1.html",
}
''' + t[j:]
# symbols, ref map, placement, blocks, notes
i = t.index("_MCU_L = "); j = t.index("def sym_for")
new = '''_dk_l = [(str(k + 1), n) for k, n in enumerate(D.DK_J1) if n not in ("3V3", "5V", "G")]
_dk_r = [(str(23 + k), n) for k, n in enumerate(D.DK_J3) if n not in ("G",)]
PROJECT_SYMS = {
    "DevKitC1": box_symbol("DevKitC1", _dk_l, _dk_r, "U", "ESP32-S3-DevKitC-1 on female headers",
                           top_pins=[("1", "3V3"), ("2", "3V3"), ("21", "5V")],
                           bot_pins=[("22", "G"), ("23", "G"), ("43", "G"), ("44", "G")]),
}
REF_SYM = {"U1": ("Regulator_Switching", "LM2596S-12"), "U2": ("Regulator_Switching", "LM2596S-12"),
           "U3": (None, "DevKitC1"),
           "Q1": ("Transistor_FET", "Q_NMOS_GSD"), "Q2": ("Transistor_FET", "Q_NMOS_GSD"),
           "L1": ("Device", "L"), "L2": ("Device", "L"),
           "C1": ("Device", "C_Polarized"), "C2": ("Device", "C_Polarized"), "C3": ("Device", "C_Polarized"),
           "C5": ("Device", "C_Polarized"),
           "D8": ("Device", "D_TVS"), "D6": ("Device", "LED"), "D7": ("Device", "LED")}
for _r in ("F1", "F2", "F4", "F5"):
    REF_SYM[_r] = ("Device", "Polyfuse")
for _r in ("D1", "D2", "D3", "D4", "D5"):
    REF_SYM[_r] = ("Device", "D_Schottky")
for _p in D.PARTS:
    if _p[0] not in REF_SYM and _p[0].startswith("J"):
        _n = len(_p[6])
        REF_SYM[_p[0]] = ("Connector_Generic", "Conn_01x%02d" % _n)


def _auto_place():
    place = {}
    cols, x0, y0, dx, dy = 10, 38.1, 38.1, 55.88, 50.8
    k = 0
    for p in D.PARTS:
        ref = p[0]
        if ref == "U3":
            place[ref] = (480.0, 150.0, 0)
            continue
        place[ref] = (x0 + (k % cols) * dx, y0 + (k // cols) * dy, 0)
        k += 1
    return place


PLACE = _auto_place()
BLOCKS = []
NOTES = [
    (38.1, 395.0, "R2 10.5k sets the charge rail: 1.23 V x (1 + 10.5k/1k) = 14.1 V; the battery sees about 13.7 V after D2 (TI LM2596 Eq. 5)."),
    (38.1, 400.0, "ESP32-S3-DevKitC-1 pin names are the Espressif header block (J1 pads 1-22, J3 pads 23-44)."),
    (38.1, 405.0, "Reed loops: 4.7k across the contact and 4.7k in series at the remote end; 10k pull-up here."),
]


'''
t = t[:i] + new + t[j:]
open(p, "w", encoding="utf-8").write(t)
print("ok")
