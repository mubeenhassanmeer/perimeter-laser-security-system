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
PLIB = "PerimeterHub_revA"
ROOT_UUID = str(uuid.uuid5(uuid.NAMESPACE_DNS, "perimeter-hub-reva-root"))
_cnt = [0]
POWER_NETS = {"GND": "GND", "+5V": "+5V", "+3V3": "+3V3"}

DATASHEETS = {
    "U1": "hardware/datasheets/TI_LM2596.pdf", "U2": "hardware/datasheets/TI_LM2596.pdf",
    "Q1": "hardware/datasheets/AOS_AO3400A.pdf", "Q2": "hardware/datasheets/AOS_AO3400A.pdf",
    "U3": "https://docs.espressif.com/projects/esp-dev-kits/en/latest/esp32s3/esp32-s3-devkitc-1/user_guide_v1.1.html",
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


_dk_l = [(str(k + 1), n) for k, n in enumerate(D.DK_J1) if n not in ("3V3", "5V", "G")]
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
            place[ref] = (482.6, 149.86, 0)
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
    for pn in ("GND", "+5V", "+3V3", "PWR_FLAG"):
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
            for a_, b_ in zip(ends, ends[1:]):                    # tie same-net pins, one symbol
                items.append(f'  (wire (pts (xy {a_[0]:.2f} {a_[1]:.2f}) (xy {b_[0]:.2f} {b_[1]:.2f})) '
                             f'(stroke (width 0) (type default)) (uuid "{uid()}"))\n')
            power(net, ends[0][0], ends[0][1], d)

    # power flags: nets fed only through connectors / passive pins
    for i, (net, x, y) in enumerate((("GND", 38.1, 368.3), ("+5V", 76.2, 368.3), ("+3V3", 114.3, 368.3), ("VDC", 152.4, 368.3), ("BUS12", 190.5, 368.3))):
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

    title = ('  (title_block (title "Perimeter Hub")\n'
             f'    (date "2026-12-19") (rev "{D.REV}")\n'
             '    (comment 1 "19 V adapter, LM2596 charger and 5 V rail, 12 V SLA backup, ESP32-S3 + 4G modem plug-ins.")\n'
             '    (comment 2 "Two 4-core node ports, siren switch, two reed loops, lid tamper."))\n')
    path = os.path.join(PROJ_DIR, D.PROJECT + ".kicad_sch")
    with open(path, "w", encoding="utf-8") as f:
        f.write(f'(kicad_sch (version 20250114) (generator "eeschema") (generator_version "10.0")\n'
                f'  (uuid "{ROOT_UUID}")\n  (paper "A2")\n{title}  (lib_symbols\n')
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
                '(uri "${KIPRJMOD}/%s.kicad_sym")(options "")(descr "Perimeter hub rev A parts"))\n)\n' % (PLIB, PLIB))
    print("schematic written:", path, len(parts), "parts")


if __name__ == "__main__":
    main()





