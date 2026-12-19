"""Writes PerimeterHub_revA.pretty/DevKitC1_Socket.kicad_mod: two 1x22 female sockets, 25.4 mm apart,
for the Espressif ESP32-S3-DevKitC-1 (pin table: Espressif user guide, header block J1/J3).
Pads 1-22 = J1 (x = 0), pads 23-44 = J3 (x = 25.4). Row spacing 25.4 mm: VERIFY against the Espressif dimensions drawing."""
import os
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "PerimeterHub_revA.pretty")
L = ['(footprint "DevKitC1_Socket" (version 20240108) (generator "pcbnew") (layer "F.Cu")',
     '  (descr "ESP32-S3-DevKitC-1 on two 1x22 female headers")',
     '  (attr through_hole)',
     '  (fp_text reference "REF**" (at 12.7 -7.5) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))',
     '  (fp_text value "DevKitC1_Socket" (at 12.7 60) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))']
def rect(layer, x1, y1, x2, y2, w, name):
    return f'  (fp_rect (start {x1} {y1}) (end {x2} {y2}) (stroke (width {w}) (type default)) (fill none) (layer "{layer}"))'
L.append(rect("F.SilkS", -1.3, -5.0, 26.7, 58.34, 0.15, "outline"))
L.append(rect("F.CrtYd", -1.8, -5.5, 27.2, 58.84, 0.05, "crtyd"))
L.append('  (fp_text user "ANT" (at 12.7 -3.0) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))')
L.append('  (fp_text user "USB" (at 12.7 56.5) (layer "F.SilkS") (effects (font (size 1 1) (thickness 0.15))))')
for i in range(44):
    col, row = divmod(i, 22)
    x, y = col * 25.4, row * 2.54
    shape = "rect" if i == 0 else "circle"
    L.append(f'  (pad "{i+1}" thru_hole {shape} (at {x} {y}) (size 1.7 1.7) (drill 1.0) (layers "*.Cu" "*.Mask"))')
L.append(')')
open(os.path.join(OUT, "DevKitC1_Socket.kicad_mod"), "w").write("\n".join(L) + "\n")
print("written")
