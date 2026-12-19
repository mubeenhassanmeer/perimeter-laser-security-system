"""Generates WarehouseNode_v1.6.kicad_sch from design.py.

Uses KiCad's stock symbols (Device, Switch, power, Converter_DCDC, Connector_Generic, Mechanical)
and a small project library for the plug-in modules. Every pin gets a short wire, then a power
symbol or a net label, grouped by function on an A3 sheet.
"""
import os, re, sys, uuid, math

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design as D  # noqa: E402

PROJ_DIR = os.path.dirname(HERE)
SYMDIR = r"C:\Program Files\KiCad\10.0\share\kicad\symbols"
PLIB = "PerimeterNode_revA"
ROOT_UUID = str(uuid.uuid5(uuid.NAMESPACE_DNS, "perimeter-node-reva-root"))
_cnt = [0]
POWER_NETS = {"GND": "GND", "+5V": "+5V"}

DATASHEETS = {
    "U1": "hardware/datasheets/TI_TPS54202.pdf",
    "U2": "hardware/datasheets/WCH_CH32V003.pdf",
    "Q1": "hardware/datasheets/AOS_AO3400A.pdf",
    "Q2": "hardware/datasheets/AOS_AO3400A.pdf",
    "D1": "https://www.vishay.com/docs/88751/ss32.pdf",
    "D2": "https://www.littelfuse.com/products/overvoltage-protection/tvs-diodes/surface-mount/smbj",
    "F1": "https://www.bourns.com/docs/Product-Datasheets/MF-MSMF.pdf",
    "J1": "https://www.phoenixcontact.com/en-us/products/pcb-header-mc-15-4-g-35-1844236",
    "J2": "https://www.phoenixcontact.com/en-us/products/pcb-header-mc-15-4-g-35-1844236",
    "J3": "https://www.phoenixcontact.com/en-us/products/pcb-header-mc-15-4-g-35-1844236",
    "J4": "https://www.phoenixcontact.com/en-us/products/pcb-header-mc-15-4-g-35-1844236",
}


def uid():
    _cnt[0] += 1
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, "wn16-%d" % _cnt[0]))


def font(size=1.27, hide=False, justify=None):
    j = f" (justify {justify})" if justify else ""
    h = " (hide yes)" if hide else ""
    return f"(effects (font (size {size} {size})){j}{h})"


# ------------------------------------------------------------------ stock symbols
def grab(lib, name):
    t = open(os.path.join(SYMDIR, lib + ".kicad_sym"), encoding="utf-8").read()
    i = t.find('\t(symbol "%s"' % name)
    if i < 0:
        raise KeyError(lib + ":" + name)
    d, j = 0, i
    while True:
        c = t[j]
        if c == "(":
            d += 1
        elif c == ")":
            d -= 1
            if d == 0:
                break
        j += 1
    return t[i:j + 1].strip()


def pins_of(txt):
    out = {}
    for m in re.finditer(r'\(pin \w+ \w+\s*\(at ([-\d.]+) ([-\d.]+) (\d+)\)\s*\(length ([\d.]+)\).*?\(number "([^"]+)"',
                         txt, re.S):
        out.setdefault(m.group(5), (float(m.group(1)), float(m.group(2)), int(m.group(3))))
    return out


def props_of(txt):
    out = {}
    for m in re.finditer(r'\(property "(Reference|Value)" "[^"]*"\s*\(at ([-\d.]+) ([-\d.]+) (\d+)\)', txt):
        rest = txt[m.end():m.end() + 300]
        j = re.search(r'\(justify ([a-z ]+)\)', rest.split("(property")[0])
        out[m.group(1)] = (float(m.group(2)), float(m.group(3)), int(m.group(4)), j.group(1) if j else None)
    return out


# ------------------------------------------------------------------ project symbols (plug-in modules)
def box_symbol(name, left, right, refp, descr, top_pins=(), bot_pins=()):
    """Box with side pins; supply pins on top (pointing up) and ground pins at the bottom."""
    n = max(len(left), len(right), 1)
    maxlen = max([len(p[1]) for p in left + right] + [3])
    w = max(10.16, round((maxlen * 2 + 4) / 2.54) * 2.54, 5.08 * (max(len(top_pins), len(bot_pins)) + 1))
    w = round(w / 5.08) * 5.08
    h = n * 2.54 + 2.54 + (2.54 if top_pins else 0) + (2.54 if bot_pins else 0)
    top = round(h / 2 / 1.27) * 1.27
    y0 = top - (2.54 if top_pins else 0)
    body = (f'    (symbol "{name}_0_1"\n      (rectangle (start {-w / 2:.2f} {top:.2f}) (end {w / 2:.2f} {top - h:.2f}) '
            f'(stroke (width 0.254) (type default)) (fill (type background)))\n    )\n')
    pins = ""
    for i, (num, nm) in enumerate(left):
        pins += (f'      (pin passive line (at {-w / 2 - 2.54:.2f} {y0 - 2.54 * (i + 1):.2f} 0) (length 2.54) '
                 f'(name "{nm}" {font()}) (number "{num}" {font()}))\n')
    for i, (num, nm) in enumerate(right):
        pins += (f'      (pin passive line (at {w / 2 + 2.54:.2f} {y0 - 2.54 * (i + 1):.2f} 180) (length 2.54) '
                 f'(name "{nm}" {font()}) (number "{num}" {font()}))\n')
    for pl, ypin, ang in ((top_pins, top + 2.54, 270), (bot_pins, top - h - 2.54, 90)):
        k = len(pl)
        for i, (num, nm) in enumerate(pl):
            x = (i - (k - 1) / 2) * 5.08
            pins += (f'      (pin passive line (at {x:.2f} {ypin:.2f} {ang}) (length 2.54) '
                     f'(name "{nm}" {font()}) (number "{num}" {font()}))\n')
    return (f'(symbol "{name}" (pin_names (offset 0.508)) (exclude_from_sim no) (in_bom yes) (on_board yes)\n'
            f'    (property "Reference" "{refp}" (at {-w / 2:.2f} {top + 1.27:.2f} 0) {font(justify="left bottom")})\n'
            f'    (property "Value" "{name}" (at {-w / 2:.2f} {top - h - 1.27:.2f} 0) {font(justify="left top")})\n'
            f'    (property "Footprint" "" (at 0 0 0) {font(hide=True)})\n'
            f'    (property "Datasheet" "" (at 0 0 0) {font(hide=True)})\n'
            f'    (property "Description" "{descr}" (at 0 0 0) {font(hide=True)})\n'
            f'{body}    (symbol "{name}_1_1"\n{pins}    )\n  )')


_MCU_L = [("1", "PC1"), ("2", "PC2"), ("3", "PC3"), ("4", "PC4"), ("5", "PC6"), ("6", "PC7"), ("7", "PD1/SWIO"), ("16", "PC0")]
_MCU_R = [("8", "PD4/A7"), ("9", "PD5/UTX"), ("10", "PD6/URX"), ("11", "PD7/NRST"), ("12", "PA1/A1"), ("13", "PA2/A0")]
PROJECT_SYMS = {
    "CH32V003A4M6": box_symbol("CH32V003A4M6", _MCU_L, _MCU_R, "U", "WCH CH32V003A4M6 RISC-V MCU SOP-16, 2.7-5.5 V",
                               top_pins=[("15", "VDD")], bot_pins=[("14", "VSS")]),
    "TPS54202DDC": box_symbol("TPS54202DDC", [("3", "VIN"), ("5", "EN"), ("6", "BOOT")],
                              [("2", "SW"), ("4", "FB")], "U", "TI TPS54202DDC 4.5-28 V 2 A step-down converter",
                              bot_pins=[("1", "GND")]),
}
# ref -> (lib, symbol)   lib None = project library
REF_SYM = {
    "J1": ("Connector_Generic", "Conn_01x04"), "J2": ("Connector_Generic", "Conn_01x04"),
    "J3": ("Connector_Generic", "Conn_01x04"), "J4": ("Connector_Generic", "Conn_01x04"),
    "J5": ("Connector_Generic", "Conn_01x02"), "J6": ("Connector_Generic", "Conn_01x03"),
    "U1": (None, "TPS54202DDC"), "U2": (None, "CH32V003A4M6"),
    "F1": ("Device", "Polyfuse"), "D1": ("Device", "D_Schottky"), "D2": ("Device", "D_TVS"),
    "D3": ("Device", "LED"), "D4": ("Device", "LED"), "L1": ("Device", "L"),
    "Q1": ("Transistor_FET", "Q_NMOS_GSD"), "Q2": ("Transistor_FET", "Q_NMOS_GSD"),
}

# sheet placement (x, y, rotation) in mm on A3, grouped by function
PLACE = {
    "J1": (38.1, 55.88, 0), "J2": (38.1, 91.44, 0), "F1": (86.36, 50.8, 90), "D1": (111.76, 50.8, 180),
    "D2": (134.62, 63.5, 270), "C1": (152.4, 63.5, 270), "C2": (170.18, 63.5, 270),
    "U1": (215.9, 55.88, 0), "C3": (215.9, 35.56, 0), "L1": (254.0, 50.8, 90),
    "C5": (274.32, 63.5, 270), "C6": (292.1, 63.5, 270),
    "R1": (233.68, 91.44, 90), "R2": (246.38, 91.44, 90), "R3": (259.08, 91.44, 90), "C4": (246.38, 76.2, 90),
    "U2": (215.9, 152.4, 0), "C7": (180.34, 139.7, 270), "C8": (162.56, 139.7, 270),
    "R4": (116.84, 152.4, 90), "R5": (116.84, 172.72, 90), "R6": (134.62, 172.72, 90),
    "R7": (116.84, 193.04, 90), "R8": (134.62, 193.04, 90),
    "Q1": (325.12, 147.32, 0), "R9": (302.26, 152.4, 90), "R11": (302.26, 167.64, 90), "R13": (325.12, 124.46, 90),
    "R15": (355.6, 124.46, 90), "J3": (355.6, 147.32, 0),
    "Q2": (325.12, 208.28, 0), "R10": (302.26, 213.36, 90), "R12": (302.26, 228.6, 90), "R14": (325.12, 185.42, 90),
    "R16": (355.6, 185.42, 90), "J4": (355.6, 208.28, 0),
    "R17": (170.18, 193.04, 90), "R18": (187.96, 193.04, 90),
    "J5": (50.8, 134.62, 0), "R19": (63.5, 124.46, 90), "J6": (50.8, 172.72, 0),
    "R20": (63.5, 195.58, 90), "D3": (81.28, 195.58, 90), "R21": (63.5, 215.9, 90), "D4": (81.28, 215.9, 90),
    "H1": (38.1, 254.0, 0), "H2": (50.8, 254.0, 0), "H3": (63.5, 254.0, 0),
}
BLOCKS = [("BUS IN / OUT, PROTECTION, 5 V BUCK", 25.4, 30.48), ("BUS LINES", 101.6, 134.62), ("MCU CH32V003A4M6", 190.5, 121.92),
          ("BEAM CHANNEL A", 292.1, 106.68), ("BEAM CHANNEL B", 292.1, 167.64),
          ("LID TAMPER, SWD", 38.1, 111.76), ("BUS MONITOR", 160.02, 177.8), ("INDICATORS", 50.8, 177.8),
          ("MECHANICAL", 38.1, 236.22)]
NOTES = [
    (190.5, 182.88, "CH32V003 runs from 2.7-5.5 V (datasheet 1.4.3), so it is fed from the 5 V rail; no 3.3 V regulator."),
    (190.5, 187.96, "Cut detector line: R15/R16 pull the input high = dark = INTRUSION (fails safe)."),
    (190.5, 193.04, "R13/R14: 0R for a laser module with its own resistor; 33R for a bare IR LED (needs collimating optics)."),
    (190.5, 198.12, "Feedback divider: Vout = 0.596 x (1 + 100k/13.3k) = 5.08 V (TI reference design Fig. 7-1)."),
]


def sym_for(ref, fpid):
    if ref in REF_SYM:
        return REF_SYM[ref]
    if ref.startswith("H"):
        return ("Mechanical", "MountingHole")
    if ref.startswith("R"):
        return ("Device", "R")
    if ref.startswith("C"):
        return ("Device", "C")
    raise KeyError(ref)


def xform(px, py, rot):
    a = math.radians(rot)
    return px * math.cos(a) - py * math.sin(a), px * math.sin(a) + py * math.cos(a)


DIRV = {0: (1, 0), 90: (0, -1), 180: (-1, 0), 270: (0, 1)}       # symbol angle -> screen vector


def snap(v):
    return round(v / 1.27) * 1.27


def main():
    parts = {p[0]: p for p in D.PARTS}
    libtxt, pins, props = {}, {}, {}
    for ref, p in parts.items():
        lib, name = sym_for(ref, p[1])
        key = (lib or PLIB) + ":" + name
        if key in libtxt:
            continue
        txt = PROJECT_SYMS[name] if lib is None else grab(lib, name)
        pins[key] = pins_of(txt)
        props[key] = props_of(txt)
        libtxt[key] = txt.replace(f'(symbol "{name}"', f'(symbol "{key}"', 1)
    for pn in ("GND", "+5V", "PWR_FLAG"):
        key = "power:" + pn
        txt = grab("power", pn)
        pins[key] = pins_of(txt)
        props[key] = props_of(txt)
        libtxt[key] = txt.replace(f'(symbol "{pn}"', f'(symbol "{key}"', 1)

    items = []
    pwr_n = [0]

    def power(net, x, y, d):
        pwr_n[0] += 1
        default = 270 if net == "GND" else 90                 # graphic direction of the stock symbol
        rot = {(270, 270): 0, (270, 0): 90, (270, 90): 180, (270, 180): 270,
               (90, 90): 0, (90, 180): 90, (90, 270): 180, (90, 0): 270}[(default, d)]
        key = "power:" + POWER_NETS[net]
        ref = "#PWR%02d" % pwr_n[0]
        items.append(f'  (symbol (lib_id "{key}") (at {x:.2f} {y:.2f} {rot}) (unit 1)\n'
                     f'    (exclude_from_sim no) (in_bom no) (on_board yes) (dnp no) (uuid "{uid()}")\n'
                     f'    (property "Reference" "{ref}" (at {x:.2f} {y:.2f} 0) {font(hide=True)})\n'
                     f'    (property "Value" "{net}" (at {x + DIRV[d][0] * 3.8:.2f} {y + DIRV[d][1] * 3.8:.2f} 0) {font()})\n'
                     f'    (property "Footprint" "" (at {x:.2f} {y:.2f} 0) {font(hide=True)})\n'
                     f'    (property "Datasheet" "" (at {x:.2f} {y:.2f} 0) {font(hide=True)})\n'
                     f'    (pin "1" (uuid "{uid()}"))\n'
                     f'    (instances (project "{D.PROJECT}" (path "/{ROOT_UUID}" (reference "{ref}") (unit 1))))\n  )\n')

    for ref, p in parts.items():
        _, fpid, value, side, rot_, at, pinmap, descr = p
        lib, name = sym_for(ref, fpid)
        key = (lib or PLIB) + ":" + name
        sx, sy, srot = PLACE[ref]
        inbom = "no" if ref.startswith("H") else "yes"
        out = (f'  (symbol (lib_id "{key}") (at {sx:.2f} {sy:.2f} {srot}) (unit 1)\n'
               f'    (exclude_from_sim no) (in_bom {inbom}) (on_board yes) (dnp no) (uuid "{uid()}")\n')
        pr = props[key]
        for fld, val in (("Reference", ref), ("Value", value)):
            fx, fy, fa, fj = pr.get(fld, (0, 0, 0, None))
            if srot in (90, 270) and lib in ("Device",) and name in ("R", "C", "Polyfuse"):
                # rotated two-pin part: put the text above / below it, horizontal
                ox, oy = 0.0, (3.0 if fld == "Reference" else -3.0)
                ang, fj = 90, None              # field angles are relative to the symbol: 90 = horizontal here
            else:
                ox, oy = xform(fx, fy, srot)
                ang = (fa + srot) % 180
            out += f'    (property "{fld}" "{val}" (at {sx + ox:.2f} {sy - oy:.2f} {ang}) {font(justify=fj)})\n'
        out += f'    (property "Footprint" "{fpid}" (at {sx:.2f} {sy:.2f} 0) {font(hide=True)})\n'
        out += f'    (property "Datasheet" "{DATASHEETS.get(ref, "~")}" (at {sx:.2f} {sy:.2f} 0) {font(hide=True)})\n'
        out += f'    (property "Description" "{descr}" (at {sx:.2f} {sy:.2f} 0) {font(hide=True)})\n'
        for num in pins[key]:
            out += f'    (pin "{num}" (uuid "{uid()}"))\n'
        out += f'    (instances (project "{D.PROJECT}" (path "/{ROOT_UUID}" (reference "{ref}") (unit 1))))\n  )\n'
        items.append(out)
        side_pwr = 0                                              # stagger power symbols on side pins
        groups = {}                                               # (net, dir) -> stub ends (top/bottom pins)
        for num, (px, py, pa) in sorted(pins[key].items(), key=lambda kv: -kv[1][1]):
            ox, oy = xform(px, py, srot)
            ax, ay = sx + ox, sy - oy
            d = (pa + 180 + srot) % 360                           # outward direction
            vx, vy = DIRV[d]
            net = pinmap.get(num)
            if ref.startswith("H"):
                continue
            if not net:
                items.append(f'  (no_connect (at {ax:.2f} {ay:.2f}) (uuid "{uid()}"))\n')
                continue
            L = 2.54
            if net in POWER_NETS and d in (0, 180) and len(pins[key]) > 2:
                L = 2.54 + 7.62 * (side_pwr % 2)
                side_pwr += 1
            ex, ey = ax + vx * L, ay + vy * L
            items.append(f'  (wire (pts (xy {ax:.2f} {ay:.2f}) (xy {ex:.2f} {ey:.2f})) '
                         f'(stroke (width 0) (type default)) (uuid "{uid()}"))\n')
            if net in POWER_NETS and d in (90, 270):
                groups.setdefault((net, d), []).append((ex, ey))
            elif net in POWER_NETS:
                power(net, ex, ey, d)
            else:
                ang = {0: 0, 180: 180, 90: 90, 270: 270}[d]
                just = "left" if d in (0, 90) else "right"
                items.append(f'  (label "{net}" (at {ex:.2f} {ey:.2f} {ang}) {font(justify=just)} (uuid "{uid()}"))\n')
        for (net, d), ends in groups.items():
            ends.sort()
            if len(ends) > 1:                                     # tie same-net pins, one symbol
                items.append(f'  (wire (pts (xy {ends[0][0]:.2f} {ends[0][1]:.2f}) (xy {ends[-1][0]:.2f} {ends[-1][1]:.2f})) '
                             f'(stroke (width 0) (type default)) (uuid "{uid()}"))\n')
            power(net, ends[0][0], ends[0][1], d)

    # power flags: nets fed only through connectors / passive pins
    for i, (net, x, y) in enumerate((("BUS_V", 63.5, 40.64), ("GND", 63.5, 106.68), ("VIN", 127.0, 40.64),
                                     ("+5V", 190.5, 40.64))):
        ref = "#FLG%02d" % (i + 1)
        items.append(f'  (symbol (lib_id "power:PWR_FLAG") (at {x:.2f} {y:.2f} 0) (unit 1)\n'
                     f'    (exclude_from_sim no) (in_bom no) (on_board yes) (dnp no) (uuid "{uid()}")\n'
                     f'    (property "Reference" "{ref}" (at {x:.2f} {y - 1.9:.2f} 0) {font(hide=True)})\n'
                     f'    (property "Value" "PWR_FLAG" (at {x:.2f} {y - 3.8:.2f} 0) {font()})\n'
                     f'    (property "Footprint" "" (at {x:.2f} {y:.2f} 0) {font(hide=True)})\n'
                     f'    (property "Datasheet" "" (at {x:.2f} {y:.2f} 0) {font(hide=True)})\n'
                     f'    (pin "1" (uuid "{uid()}"))\n'
                     f'    (instances (project "{D.PROJECT}" (path "/{ROOT_UUID}" (reference "{ref}") (unit 1))))\n  )\n')
        items.append(f'  (wire (pts (xy {x:.2f} {y:.2f}) (xy {x:.2f} {y + 2.54:.2f})) (stroke (width 0) (type default)) (uuid "{uid()}"))\n')
        if net in POWER_NETS:
            power(net, x, y + 2.54, 270)
        else:
            items.append(f'  (label "{net}" (at {x:.2f} {y + 2.54:.2f} 270) {font(justify="right")} (uuid "{uid()}"))\n')

    for title, x, y in BLOCKS:
        items.append(f'  (text "{title}" (exclude_from_sim no) (at {x:.2f} {y:.2f} 0) '
                     f'(effects (font (size 2 2) (thickness 0.3) (bold yes)) (justify left)) (uuid "{uid()}"))\n')
    for x, y, t in NOTES:
        items.append(f'  (text "{t}" (exclude_from_sim no) (at {x:.2f} {y:.2f} 0) {font(1.27, justify="left")} (uuid "{uid()}"))\n')

    title = ('  (title_block (title "Perimeter Beam Node")\n'
             f'    (date "2026-12-19") (rev "{D.REV}")\n'
             '    (comment 1 "Two beam channels, CH32V003 MCU, TPS54202 5 V buck from the 12-14 V bus.")\n'
             '    (comment 2 "4-core bus: +V, GND, UP (node to hub), DN (hub to nodes)"))\n')
    path = os.path.join(PROJ_DIR, D.PROJECT + ".kicad_sch")
    with open(path, "w", encoding="utf-8") as f:
        f.write(f'(kicad_sch (version 20250114) (generator "eeschema") (generator_version "10.0")\n'
                f'  (uuid "{ROOT_UUID}")\n  (paper "A3")\n{title}  (lib_symbols\n')
        for t in libtxt.values():
            f.write("    " + t + "\n")
        f.write("  )\n")
        for it in items:
            f.write(it)
        f.write('  (sheet_instances (path "/" (page "1")))\n)\n')
    # project symbol library (for editing in KiCad)
    with open(os.path.join(PROJ_DIR, PLIB + ".kicad_sym"), "w", encoding="utf-8") as f:
        f.write('(kicad_symbol_lib (version 20241209) (generator "kicad_symbol_editor")\n')
        for n, t in PROJECT_SYMS.items():
            f.write("  " + t + "\n")
        f.write(")\n")
    with open(os.path.join(PROJ_DIR, "sym-lib-table"), "w", encoding="ascii") as f:
        f.write('(sym_lib_table\n  (version 7)\n  (lib (name "%s")(type "KiCad")'
                '(uri "${KIPRJMOD}/%s.kicad_sym")(options "")(descr "Perimeter node rev A parts"))\n)\n' % (PLIB, PLIB))
    print("schematic written:", path, len(parts), "parts")


if __name__ == "__main__":
    main()




