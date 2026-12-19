"""Assemble enclosure base + PCB + lid in SolidWorks and save the assembly, STEP and a PNG."""
import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sw_common import *
from make_boxes import SPEC, OUT as PARTS
HERE = os.path.dirname(os.path.abspath(__file__))
sw = app()


def add(asm, path, x=0, y=0, z=0):
    return asm.AddComponent5(path, 0, "", False, "", x, y, z)


def import_step(step, name):
    out = os.path.join(PARTS, name + ".SLDPRT")
    err, warn = I4(), I4()
    doc = sw.LoadFile4(step, "r", NULL, err)
    print("LoadFile4 err", err.value if hasattr(err, "value") else err)
    if doc is None:
        raise RuntimeError("STEP import failed: " + step)
    save(doc, out)
    sw.CloseDoc(doc.GetTitle)
    return out


def build(kind, pcb_step):
    pcb_part = import_step(pcb_step, kind + "_pcb")
    L, W, H, wall, pl, pw, post = SPEC[kind]
    opened = []
    for n in (kind + "_base", kind + "_lid"):
        opened.append(sw.OpenDoc6(os.path.join(PARTS, n + ".SLDPRT"), 1, 1, "", I4(), I4()))
    pdoc = sw.OpenDoc6(pcb_part, 1, 1, "", I4(), I4())
    opened.append(pdoc)
    box = pdoc.GetPartBox(True)                       # xmin, ymin, zmin, xmax, ymax, zmax of the imported board
    info = {"pcb_part_box_mm": [round(v * 1000, 1) for v in box]}
    tpl = sw.GetUserPreferenceStringValue(9)
    asm = sw.NewDocument(tpl, 0, 0, 0)
    title = asm.GetTitle
    sw.ActivateDoc2(title, False, I4())
    asm = sw.ActiveDoc
    add(asm, os.path.join(PARTS, kind + "_base.SLDPRT"), 0, 0, H / 2)   # SolidWorks places the part bounding-box centre at the insertion point
    add(asm, os.path.join(PARTS, kind + "_lid.SLDPRT"), 0, 0, H + 0.075 + 0.0015)   # lid lifted 75 mm (exploded view)
    dz = wall + post + (box[2] + box[5]) / 2        # board underside (z = 0 in the STEP) rests on the posts
    add(asm, pcb_part, 0, 0, dz)
    asm.ViewZoomtofit2()
    asm.ShowNamedView2("*Front", 1)
    asm.ActiveView.RotateAboutCenter(0.45, -0.75)
    asm.ViewZoomtofit2()
    p = os.path.join(HERE, kind + "_assembly.SLDASM")
    save(asm, p)
    png = os.path.join(HERE, "images", kind + "_assembly.png")
    os.makedirs(os.path.dirname(png), exist_ok=True)
    asm.SaveAs3(png, 0, 2)
    step = os.path.join(HERE, "step", kind + "_assembly.step")
    asm.Extension.SaveAs(step, 0, 1, NULL, I4(), I4())
    info.update(asm=os.path.exists(p), png=os.path.exists(png), step=os.path.exists(step))
    sw.CloseDoc(title)
    for d in opened:
        sw.CloseDoc(d.GetTitle)
    return info


if __name__ == "__main__":
    res = {}
    for kind, f in (("node", "PerimeterNode_revA.step"), ("hub", "PerimeterHub_revA.step")):
        try:
            res[kind] = build(kind, os.path.join(HERE, "step", f))
        except Exception as e:
            res[kind] = {"error": repr(e)}
    print(json.dumps(res, indent=1))
