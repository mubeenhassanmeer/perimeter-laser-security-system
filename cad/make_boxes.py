"""Hub and node enclosures (base + lid) in SolidWorks via COM. Z is up; sizes in metres."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sw_common import *

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "parts")
os.makedirs(OUT, exist_ok=True)
sw = app()
PLANE = "Front Plane"                                   # sketch in XY, extrude along +Z
SPEC = {   # name: (L, W, H, wall, PCB L, PCB W, post height above floor, boss offset from inner wall)
    "hub": (0.195, 0.120, 0.055, 0.003, 0.175, 0.100, 0.008),
    "node": (0.095, 0.060, 0.032, 0.0025, 0.080, 0.044, 0.006),
}
HOLES = {"hub": [(3.5, 3.5), (160, 3.5), (3.5, 96.5), (160, 96.5)],      # mm, from the PCB top-left
         "node": [(3.5, 22.0), (76.5, 22.0), (47.0, 3.5)]}


def sketch_circles(doc, pts, r_out, r_in=None):
    sm = doc.SketchManager
    for (x, y) in pts:
        sm.CreateCircleByRadius(x, y, 0, r_out)
        if r_in:
            sm.CreateCircleByRadius(x, y, 0, r_in)


def pcb_to_box(kind, hole):
    L, W, H, wall, pl, pw, post = SPEC[kind]
    x0, y0 = -pl / 2, pw / 2                      # PCB top-left in box coordinates (PCB centred in the box)
    return (x0 + hole[0] * 1e-3, y0 - hole[1] * 1e-3)


def make_base(kind):
    L, W, H, wall, pl, pw, post = SPEC[kind]
    doc = new_part(sw)
    # walls: outer minus inner rectangle
    select(doc, PLANE, "PLANE"); sm = doc.SketchManager; sm.InsertSketch(True)
    sm.CreateCornerRectangle(-L / 2, -W / 2, 0, L / 2, W / 2, 0)
    sm.CreateCornerRectangle(-L / 2 + wall, -W / 2 + wall, 0, L / 2 - wall, W / 2 - wall, 0)
    sm.InsertSketch(True); extrude(doc, H)
    # floor
    rect_sketch(doc, PLANE, L, W); extrude(doc, wall)
    # screw posts with a 2.8 mm pilot hole (M3 self-tapping)
    select(doc, PLANE, "PLANE"); sm.InsertSketch(True)
    sketch_circles(doc, [pcb_to_box(kind, h) for h in HOLES[kind]], 0.0045, 0.0014)
    sm.InsertSketch(True); extrude(doc, wall + post)
    p = os.path.join(OUT, kind + "_base.SLDPRT"); save(doc, p)
    return doc, p


def make_lid(kind):
    L, W, H, wall, pl, pw, post = SPEC[kind]
    doc = new_part(sw)
    select(doc, PLANE, "PLANE"); sm = doc.SketchManager; sm.InsertSketch(True)
    sm.CreateCornerRectangle(-L / 2, -W / 2, 0, L / 2, W / 2, 0)
    sketch_circles(doc, [pcb_to_box(kind, h) for h in HOLES[kind]], 0.0017)
    sm.InsertSketch(True); extrude(doc, 0.003)
    p = os.path.join(OUT, kind + "_lid.SLDPRT"); save(doc, p)
    return doc, p


if __name__ == "__main__":
    res = {}
    for kind in ("hub", "node"):
        for fn in (make_base, make_lid):
            doc, p = fn(kind)
            res[os.path.basename(p)] = os.path.getsize(p) if os.path.exists(p) else 0
            sw.CloseDoc(doc.GetTitle)
    print(json.dumps(res, indent=1))
