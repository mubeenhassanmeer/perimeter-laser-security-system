"""Builds the node PCB (placement, outline, silkscreen). Routing: route.py.
Run with KiCad's python.
"""
import os, sys, math
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design as D  # noqa: E402
import gen_sch as GS  # noqa: E402

PROJ_DIR = os.path.dirname(HERE)
NC_NAMES = {
    "U1": {"5": "EN"},
    "U2": D.MCU_NC,
}
KICAD_FP = r"C:\Program Files\KiCad\10.0\share\kicad\footprints"
OX, OY = 100.0, 60.0            # board origin on the KiCad sheet


def mm(v):
    return pcbnew.FromMM(v)


def P(x, y):
    return pcbnew.VECTOR2I(mm(OX + x), mm(OY + y))


def load_fp(fpid):
    lib, name = fpid.split(":", 1)
    path = os.path.join(PROJ_DIR, lib + ".pretty") if lib == D.FPLIB else os.path.join(KICAD_FP, lib + ".pretty")
    fp = pcbnew.FootprintLoad(path, name)
    if fp is None:
        raise RuntimeError("footprint not found: " + fpid)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp


def text(board, txt, x, y, size=1.0, back=False, rot=0, bold=False, just=0):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(txt)
    t.SetLayer(pcbnew.B_SilkS if back else pcbnew.F_SilkS)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    t.SetTextThickness(mm(size * (0.2 if bold else 0.15)))
    t.SetTextAngleDegrees(rot)
    if just < 0:
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_LEFT)
    elif just > 0:
        t.SetHorizJustify(pcbnew.GR_TEXT_H_ALIGN_RIGHT)
    if back:
        t.SetMirrored(True)
    t.SetPosition(P(x, y))
    board.Add(t)
    return t


def seg(board, a, b, layer, w):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(P(*a)); s.SetEnd(P(*b))
    s.SetLayer(layer); s.SetWidth(mm(w))
    board.Add(s)


def arc(board, c, start, mid, end, layer, w):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_ARC)
    s.SetArcGeometry(P(*start), P(*mid), P(*end))
    s.SetLayer(layer); s.SetWidth(mm(w))
    board.Add(s)


def outline(board):
    W, H, r = D.BOARD_W, D.BOARD_H, D.CORNER_R
    e = pcbnew.Edge_Cuts
    seg(board, (r, 0), (W - r, 0), e, 0.1)
    seg(board, (W, r), (W, H - r), e, 0.1)
    seg(board, (W - r, H), (r, H), e, 0.1)
    seg(board, (0, H - r), (0, r), e, 0.1)
    k = r * (1 - math.sqrt(0.5))
    arc(board, None, (W - r, 0), (W - k, k), (W, r), e, 0.1)
    arc(board, None, (W, H - r), (W - k, H - k), (W - r, H), e, 0.1)
    arc(board, None, (r, H), (k, H - k), (0, H - r), e, 0.1)
    arc(board, None, (0, r), (k, k), (r, 0), e, 0.1)


def place(board, fp, side, rot, at):
    fp.SetPosition(pcbnew.VECTOR2I(0, 0))
    fp.SetOrientationDegrees(rot)
    if side == "B":
        fp.Flip(pcbnew.VECTOR2I(0, 0), pcbnew.FLIP_DIRECTION_LEFT_RIGHT)
    fp.Move(P(*at))


def build(path):
    board = pcbnew.NewBoard(path)
    board.SetCopperLayerCount(2)
    ds = board.GetDesignSettings()
    nc = ds.m_NetSettings.GetDefaultNetclass()
    nc.SetClearance(mm(D.CLEARANCE)); nc.SetTrackWidth(mm(0.25))
    nc.SetViaDiameter(mm(0.6)); nc.SetViaDrill(mm(0.3))
    ds.m_CopperEdgeClearance = mm(0.3)
    ds.m_MinClearance = mm(D.CLEARANCE)
    ds.m_TrackMinWidth = mm(0.2)
    ds.m_ViasMinSize = mm(0.6)
    ds.m_MinThroughDrill = mm(0.3)
    ds.m_HoleClearance = mm(0.25)

    outline(board)
    nets = {}

    def net(name):
        if name not in nets:
            # schematic local labels become "/NAME"; power symbols keep their plain name
            full = name if (name == "GND" or name.startswith("+")) else "/" + name
            n = pcbnew.NETINFO_ITEM(board, full)
            board.Add(n)
            nets[name] = n
        return nets[name]

    for ref, fpid, value, side, rot, at, pinmap, descr in D.PARTS:
        fp = load_fp(fpid)
        fp.SetReference(ref)
        fp.SetValue(value)
        board.Add(fp)
        place(board, fp, side, rot, at)
        for pad in fp.Pads():
            n = pinmap.get(pad.GetNumber())
            if n:
                pad.SetNet(net(n))
            elif ref in NC_NAMES and pad.GetNumber() in NC_NAMES[ref]:
                nm = "unconnected-(%s-%s-Pad%s)" % (ref, NC_NAMES[ref][pad.GetNumber()], pad.GetNumber())
                ni = pcbnew.NETINFO_ITEM(board, nm)
                board.Add(ni)
                pad.SetNet(ni)
        fp.SetField("Description", descr)
        fp.SetField("Datasheet", GS.DATASHEETS.get(ref, "~"))
        r = fp.Reference()
        r.SetTextSize(pcbnew.VECTOR2I(mm(0.8), mm(0.8)))
        r.SetTextThickness(mm(0.12))
        fp.Value().SetVisible(False)
        if ref.startswith("H"):
            r.SetVisible(False)
    silk(board)
    place_refs(board)
    return board, nets


def silk(board):
    text(board, "BEAM NODE  " + D.REV, 30.0, 1.4, 0.9, bold=True)
    for lab, y in (("+V", 4.5), ("GND", 8.0), ("UP", 11.5), ("DN", 15.0)):
        text(board, lab, 12.8, y, 0.8)
        text(board, lab, 67.2, y + 10.5 if False else y, 0.8)
    for lab, y in (("LA", 29.0), ("LK", 32.5), ("D", 36.0), ("G", 39.5)):
        text(board, lab, 12.8, y, 0.8)
        text(board, lab, 67.2, y, 0.8)

def _bbox_mm(item):
    bb = item.GetBoundingBox()
    return (pcbnew.ToMM(bb.GetLeft()) - OX, pcbnew.ToMM(bb.GetTop()) - OY,
            pcbnew.ToMM(bb.GetRight()) - OX, pcbnew.ToMM(bb.GetBottom()) - OY)


def _hit(a, b, m=0.15):
    return not (a[2] + m <= b[0] or b[2] + m <= a[0] or a[3] + m <= b[1] or b[3] + m <= a[1])


def place_refs(board):
    """Put each reference next to its part where it does not touch a pad, a hole or other text."""
    W, H = D.BOARD_W, D.BOARD_H
    obst = {True: [], False: []}               # back?, list of boxes
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            bb = _bbox_mm(pad)
            if pad.IsOnLayer(pcbnew.F_Cu) or pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                obst[False].append(bb)
            if pad.IsOnLayer(pcbnew.B_Cu) or pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                obst[True].append(bb)
        for g in fp.GraphicalItems():
            if g.GetLayer() not in (pcbnew.F_SilkS, pcbnew.B_SilkS):
                continue
            side = g.GetLayer() == pcbnew.B_SilkS
            if g.GetClass() == "PCB_SHAPE" and g.GetShape() == pcbnew.SHAPE_T_RECT:
                x1, y1, x2, y2 = _bbox_mm(g)       # a rectangle blocks only its four edges
                obst[side] += [(x1, y1, x2, y1), (x1, y2, x2, y2), (x1, y1, x1, y2), (x2, y1, x2, y2)]
            else:
                obst[side].append(_bbox_mm(g))
    for d in board.GetDrawings():
        if d.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS):
            obst[d.GetLayer() == pcbnew.B_SilkS].append(_bbox_mm(d))
    for fp in sorted(board.GetFootprints(), key=lambda f: f.GetReference()):
        r = fp.Reference()
        if not r.IsVisible():
            continue
        back = fp.IsFlipped()
        lay = pcbnew.B_CrtYd if back else pcbnew.F_CrtYd
        cb = fp.GetCourtyard(lay).BBox()
        x1, y1 = pcbnew.ToMM(cb.GetLeft()) - OX, pcbnew.ToMM(cb.GetTop()) - OY
        x2, y2 = pcbnew.ToMM(cb.GetRight()) - OX, pcbnew.ToMM(cb.GetBottom()) - OY
        cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
        big = (x2 - x1) > 14 and (y2 - y1) > 14
        cands = []
        if big:                                  # modules: label inside the outline, near a corner
            cands += [(x1 + 3.0, y1 + 2.4, 0), (x2 - 3.0, y1 + 2.4, 0), (x1 + 3.0, y2 - 2.4, 0), (x2 - 3.0, y2 - 2.4, 0),
                      (cx, cy + 3.5, 0), (cx, cy - 3.5, 0), (cx - 10, cy, 0), (cx + 10, cy, 0)]
        cands += [(cx, y1 - 0.7, 0), (cx, y2 + 0.7, 0), (x1 - 0.7, cy, 90), (x2 + 0.7, cy, 90),
                  (x1 - 0.7, y1 - 0.7, 0), (x2 + 0.7, y1 - 0.7, 0), (x1 - 0.7, y2 + 0.7, 0), (x2 + 0.7, y2 + 0.7, 0)]
        placed = False
        for (x, y, rot) in cands:
            r.SetTextAngleDegrees(rot if not back else rot)
            r.SetPosition(P(x, y))
            bb = _bbox_mm(r)
            if bb[0] < 0.4 or bb[1] < 0.4 or bb[2] > W - 0.4 or bb[3] > H - 0.4:
                continue
            if any(_hit(bb, o) for o in obst[back]):
                continue
            obst[back].append(bb)
            placed = True
            break
        if not placed:
            print("   ref not placed cleanly:", fp.GetReference())


def main():
    out = os.path.join(PROJ_DIR, D.PROJECT + ".kicad_pcb")
    board, nets = build(out)
    pcbnew.SaveBoard(out, board)
    print("saved", out, "nets:", len(nets))
    for fp in board.GetFootprints():
        lay = pcbnew.B_CrtYd if fp.IsFlipped() else pcbnew.F_CrtYd
        bb = fp.GetCourtyard(lay).BBox()
        pads = sorted(fp.Pads(), key=lambda p: (len(p.GetNumber()), p.GetNumber()))
        p1 = pads[0] if pads else None
        print("%-4s %s crtyd x %6.2f..%6.2f y %6.2f..%6.2f  pad%s @ %s" % (
            fp.GetReference(), "B" if fp.IsFlipped() else "F",
            pcbnew.ToMM(bb.GetLeft()) - OX, pcbnew.ToMM(bb.GetRight()) - OX,
            pcbnew.ToMM(bb.GetTop()) - OY, pcbnew.ToMM(bb.GetBottom()) - OY,
            p1.GetNumber() if p1 else "-",
            (round(pcbnew.ToMM(p1.GetPosition().x) - OX, 2), round(pcbnew.ToMM(p1.GetPosition().y) - OY, 2)) if p1 else "-"))


if __name__ == "__main__":
    main()



