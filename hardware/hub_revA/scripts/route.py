"""Grid A* autorouter for the 2-layer Warehouse Node board + GND pours.

Run with KiCad's python:  python.exe route.py
Builds the placed board (gen_pcb.build), routes every net in design.ROUTE_ORDER,
adds GND stitching vias + GND zones on F.Cu and B.Cu, fills and saves.
"""
import os, sys, heapq, math, time
import numpy as np
import pcbnew

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import design as D          # noqa: E402
import gen_pcb as GP        # noqa: E402

G = 0.254                                   # routing grid (mm) - 2.54 mm pitch / 10
NX = int(round(D.BOARD_W / G)) + 1
NY = int(round(D.BOARD_H / G)) + 1
N = NX * NY
CLR = D.CLEARANCE
EPS = 0.06                                  # covers diagonal-step geometry between grid points
EDGE_CLR = 0.3
VIA_D, VIA_DRILL = 0.6, 0.3
LAYER_COST = (1.0, 1.25)                    # slight preference for F.Cu
VIA_COST = 30.0
NOCONN = 10 ** 6                            # id for copper without a net
OX, OY = GP.OX, GP.OY
R2 = math.sqrt(2)
# moves in angular order (E, NE, N, NW, W, SW, S, SE) so a turn = difference of indices
MOVES = [(1, 0, 1.0), (1, -1, R2), (0, -1, 1.0), (-1, -1, R2),
         (-1, 0, 1.0), (-1, 1, R2), (0, 1, 1.0), (1, 1, R2)]
TURN_COST = (0.0, 1.5, 6.0, 40.0, None)     # per 0/45/90/135/180 degree change: long straight runs


def to_mm(v):
    return pcbnew.ToMM(v)


class Grid:
    def __init__(self):
        self.radii = {}
        self.maps = {}
        self.xs = np.arange(NX) * G
        self.ys = np.arange(NY) * G

    def radius(self, half_width):
        r = round(half_width + CLR + EPS, 3)
        if r not in self.maps:
            arr = np.zeros((2, NY, NX), dtype=np.int64)
            # board-edge keep-out
            X, Y = np.meshgrid(self.xs, self.ys)
            de = np.minimum(np.minimum(X, D.BOARD_W - X), np.minimum(Y, D.BOARD_H - Y))
            edge = de < (half_width + EDGE_CLR + EPS)
            arr[0][edge] = -1
            arr[1][edge] = -1
            self.maps[r] = arr
            for shape in getattr(self, "shapes", []):
                self._stamp(arr, r, *shape)
        return r

    def add(self, kind, geom, net, layers):
        if not hasattr(self, "shapes"):
            self.shapes = []
        self.shapes.append((kind, geom, net, layers))
        for r, arr in self.maps.items():
            self._stamp(arr, r, kind, geom, net, layers)

    def _stamp(self, arr, r, kind, geom, net, layers):
        if kind == "circle":
            cx, cy, rad = geom
            bx1, by1, bx2, by2 = cx - rad, cy - rad, cx + rad, cy + rad
        elif kind == "rect":
            bx1, by1, bx2, by2 = geom
        else:  # seg
            x1, y1, x2, y2, rad = geom
            bx1, by1, bx2, by2 = min(x1, x2) - rad, min(y1, y2) - rad, max(x1, x2) + rad, max(y1, y2) + rad
        ix0 = max(0, int(math.floor((bx1 - r) / G))); ix1 = min(NX - 1, int(math.ceil((bx2 + r) / G)))
        iy0 = max(0, int(math.floor((by1 - r) / G))); iy1 = min(NY - 1, int(math.ceil((by2 + r) / G)))
        if ix0 > ix1 or iy0 > iy1:
            return
        X, Y = np.meshgrid(self.xs[ix0:ix1 + 1], self.ys[iy0:iy1 + 1])
        if kind == "circle":
            d = np.hypot(X - cx, Y - cy) - rad
        elif kind == "rect":
            dx = np.maximum(np.maximum(bx1 - X, X - bx2), 0)
            dy = np.maximum(np.maximum(by1 - Y, Y - by2), 0)
            d = np.hypot(dx, dy)
        else:
            vx, vy = x2 - x1, y2 - y1
            L2 = vx * vx + vy * vy
            if L2 == 0:
                t = np.zeros_like(X)
            else:
                t = np.clip(((X - x1) * vx + (Y - y1) * vy) / L2, 0, 1)
            d = np.hypot(X - (x1 + t * vx), Y - (y1 + t * vy)) - rad
        mask = d < r
        for l in layers:
            sub = arr[l, iy0:iy1 + 1, ix0:ix1 + 1]
            free = mask & (sub == 0)
            clash = mask & (sub != 0) & (sub != net)
            sub[free] = net
            sub[clash] = -1

    def legal(self, r, net):
        arr = self.maps[r]
        return [((arr[l] == 0) | (arr[l] == net)).astype(np.uint8).ravel().tobytes() for l in (0, 1)]


def pad_geom(pad):
    """(kind, geom) in board-local mm."""
    bb = pad.GetBoundingBox()
    x1, y1 = to_mm(bb.GetLeft()) - OX, to_mm(bb.GetTop()) - OY
    x2, y2 = to_mm(bb.GetRight()) - OX, to_mm(bb.GetBottom()) - OY
    shape = pad.GetShape(pcbnew.F_Cu) if pad.IsOnLayer(pcbnew.F_Cu) else pad.GetShape(pcbnew.B_Cu)
    cx, cy = (x1 + x2) / 2, (y1 + y2) / 2
    w, h = x2 - x1, y2 - y1
    if shape == pcbnew.PAD_SHAPE_CIRCLE:
        return "circle", (cx, cy, w / 2)
    if shape == pcbnew.PAD_SHAPE_OVAL:
        if h >= w:
            return "seg", (cx, cy - (h - w) / 2, cx, cy + (h - w) / 2, w / 2)
        return "seg", (cx - (w - h) / 2, cy, cx + (w - h) / 2, cy, h / 2)
    return "rect", (x1, y1, x2, y2)


def pad_layers(pad):
    ls = []
    if pad.IsOnLayer(pcbnew.F_Cu):
        ls.append(0)
    if pad.IsOnLayer(pcbnew.B_Cu):
        ls.append(1)
    return ls


def inside_cells(kind, geom, shrink=0.05):
    if kind == "circle":
        cx, cy, r = geom
        bx1, by1, bx2, by2 = cx - r, cy - r, cx + r, cy + r
    elif kind == "rect":
        bx1, by1, bx2, by2 = geom
    else:
        x1, y1, x2, y2, r = geom
        bx1, by1, bx2, by2 = min(x1, x2) - r, min(y1, y2) - r, max(x1, x2) + r, max(y1, y2) + r
    cells = []
    for iy in range(max(0, int(math.ceil(by1 / G))), min(NY - 1, int(math.floor(by2 / G))) + 1):
        for ix in range(max(0, int(math.ceil(bx1 / G))), min(NX - 1, int(math.floor(bx2 / G))) + 1):
            x, y = ix * G, iy * G
            if kind == "circle":
                ok = math.hypot(x - cx, y - cy) <= r - shrink
            elif kind == "rect":
                ok = bx1 + shrink <= x <= bx2 - shrink and by1 + shrink <= y <= by2 - shrink
            else:
                vx, vy = x2 - x1, y2 - y1
                L2 = vx * vx + vy * vy
                t = 0 if L2 == 0 else max(0, min(1, ((x - x1) * vx + (y - y1) * vy) / L2))
                ok = math.hypot(x - (x1 + t * vx), y - (y1 + t * vy)) <= r - shrink
            if ok:
                cells.append(iy * NX + ix)
    return cells


def astar(srcs, targets, tgt_pts, legal, via_ok, region):
    x0, y0, x1, y1 = region
    INF = float("inf")
    g = {}
    parent = {}
    heap = []
    tp = tgt_pts

    def h(idx):
        iy, ix = divmod(idx, NX)
        best = INF
        for (px, py) in tp:
            dx = abs(ix - px); dy = abs(iy - py)
            v = (dx + dy) + (math.sqrt(2) - 2) * min(dx, dy)
            if v < best:
                best = v
        return best

    # state key = s * 9 + dir  (dir 8 = no direction yet / just changed layer)
    for s in srcs:
        k = s * 9 + 8
        g[k] = 0.0
        heapq.heappush(heap, (h(s % N), 0.0, k))
    expanded = 0
    while heap:
        f, gc, k = heapq.heappop(heap)
        if gc > g.get(k, INF):
            continue
        s, d = divmod(k, 9)
        if s in targets:
            path = [s]
            kk = k
            while kk in parent:
                kk = parent[kk]
                if kk // 9 != path[-1]:
                    path.append(kk // 9)
            return path[::-1], expanded
        expanded += 1
        if expanded > 1500000:
            return None, expanded
        l, idx = divmod(s, N)
        iy, ix = divmod(idx, NX)
        lg = legal[l]
        lc = LAYER_COST[l]
        for m, (dx, dy, c) in enumerate(MOVES):
            if d != 8:
                diff = abs(m - d)
                diff = min(diff, 8 - diff)
                tc = TURN_COST[diff]
                if tc is None:
                    continue
            else:
                tc = 0.0
            nx_, ny_ = ix + dx, iy + dy
            if nx_ < x0 or nx_ > x1 or ny_ < y0 or ny_ > y1:
                continue
            nidx = ny_ * NX + nx_
            if not lg[nidx]:
                continue
            nk = (l * N + nidx) * 9 + m
            ng = gc + c * lc + tc
            if ng < g.get(nk, INF):
                g[nk] = ng
                parent[nk] = k
                heapq.heappush(heap, (ng + h(nidx), ng, nk))
        if via_ok[idx]:
            ol = 1 - l
            if legal[ol][idx]:
                nk = (ol * N + idx) * 9 + 8
                ng = gc + VIA_COST
                if ng < g.get(nk, INF):
                    g[nk] = ng
                    parent[nk] = k
                    heapq.heappush(heap, (ng + h(idx), ng, nk))
    return None, expanded


def straighten(points, legal):
    """points: list of (l, ix, iy) on one layer. Replace staircases with 0/45/90 deg runs."""
    out = [points[0]]
    i = 0
    n = len(points)
    while i < n - 1:
        best = i + 1
        l, ax, ay = points[i]
        for j in range(n - 1, i + 1, -1):
            _, bx, by = points[j]
            dx, dy = bx - ax, by - ay
            if not (dx == 0 or dy == 0 or abs(dx) == abs(dy)):
                continue
            steps = max(abs(dx), abs(dy))
            sx, sy = (dx > 0) - (dx < 0), (dy > 0) - (dy < 0)
            ok = True
            for k in range(1, steps):
                if not legal[l][(ay + sy * k) * NX + (ax + sx * k)]:
                    ok = False
                    break
            if ok:
                best = j
                break
        out.append(points[best])
        i = best
    # merge collinear
    merged = [out[0]]
    for k in range(1, len(out) - 1):
        _, ax, ay = merged[-1]
        _, bx, by = out[k]
        _, cx, cy = out[k + 1]
        d1 = (sign(bx - ax), sign(by - ay))
        d2 = (sign(cx - bx), sign(cy - by))
        if d1 != d2:
            merged.append(out[k])
    merged.append(out[-1])
    return merged


def sign(v):
    return (v > 0) - (v < 0)


class Router:
    def __init__(self, board, nets):
        self.board = board
        self.nets = nets                         # name -> NETINFO_ITEM
        self.netid = {name: i + 1 for i, name in enumerate(sorted(nets))}
        self.grid = Grid()
        self.via_r = self.grid.radius(VIA_D / 2)
        self.pads = []                           # (pad, netname, kind, geom, layers)
        for fp in board.GetFootprints():
            for pad in fp.Pads():
                npth = pad.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH
                if not pad.IsOnCopperLayer() and not npth:
                    continue
                kind, geom = pad_geom(pad)
                if npth:                         # keep copper 0.3 mm off every bare hole
                    if kind == "circle":
                        geom = (geom[0], geom[1], geom[2] + 0.1)
                nn = pad.GetNetname().lstrip("/")
                nid = self.netid.get(nn, NOCONN) if nn else NOCONN
                layers = [0, 1] if npth else pad_layers(pad)
                self.pads.append((pad, nn, kind, geom, layers))
                self.grid.add(kind, geom, nid, layers)
        self.tracks = 0
        self.vias = 0
        self.failed = []
        self.tree_cells = {}                     # net -> set(state)

    def width(self, name):
        if getattr(self, "width_override", None):
            return self.width_override
        return D.NET_WIDTH.get(name, 0.25)

    def terminals(self, name, only=None):
        groups = []
        for pad, nn, kind, geom, layers in self.pads:
            if nn != name:
                continue
            fp = pad.GetParentFootprint()
            if only is not None and (fp.GetReference(), pad.GetNumber()) not in only:
                continue
            cells = inside_cells(kind, geom)
            states = set()
            for l in layers:
                for c in cells:
                    states.add(l * N + c)
            if kind == "circle":
                cx, cy = geom[0], geom[1]
            elif kind == "rect":
                cx, cy = (geom[0] + geom[2]) / 2, (geom[1] + geom[3]) / 2
            else:
                cx, cy = (geom[0] + geom[2]) / 2, (geom[1] + geom[3]) / 2
            groups.append({"states": states, "center": (cx, cy), "ref": fp.GetReference(), "pad": pad.GetNumber()})
        # merge terminals whose cells overlap (overlapping pads are already connected)
        merged = []
        for t in groups:
            for m in merged:
                if m["states"] & t["states"]:
                    m["states"] |= t["states"]
                    break
            else:
                merged.append(t)
        return merged

    def route_net(self, name, only=None):
        nid = self.netid[name]
        w = self.width(name)
        r = self.grid.radius(w / 2)
        terms = self.terminals(name, only)
        if len(terms) < 2:
            return True
        legal = self.grid.legal(r, nid)
        lv = self.grid.legal(self.via_r, nid)
        via_ok = bytes(a & b & c & d for a, b, c, d in zip(lv[0], lv[1], legal[0], legal[1]))
        # filter terminal states by legality
        for t in terms:
            t["states"] = {s for s in t["states"] if legal[s // N][s % N]}
            if not t["states"]:
                print("   !! no legal cell inside pad", name, t["ref"], t["pad"])
        # start from the terminal closest to the centroid
        cxs = sum(t["center"][0] for t in terms) / len(terms)
        cys = sum(t["center"][1] for t in terms) / len(terms)
        terms.sort(key=lambda t: math.hypot(t["center"][0] - cxs, t["center"][1] - cys))
        tree = set(terms[0]["states"])
        remaining = terms[1:]
        ok_all = True
        while remaining:
            targets = {}
            pts = []
            for k, t in enumerate(remaining):
                for s in t["states"]:
                    targets[s] = k
                pts.append((t["center"][0] / G, t["center"][1] / G))
            xs = [t["center"][0] for t in remaining] + [((s % N) % NX) * G for s in list(tree)[:400]]
            ys = [t["center"][1] for t in remaining] + [((s % N) // NX) * G for s in list(tree)[:400]]
            path = None
            for margin in (10.0, 30.0, 200.0):
                region = (max(0, int((min(xs) - margin) / G)), max(0, int((min(ys) - margin) / G)),
                          min(NX - 1, int((max(xs) + margin) / G)), min(NY - 1, int((max(ys) + margin) / G)))
                path, exp = astar(tree, targets, pts, legal, via_ok, region)
                if path:
                    break
            if not path:
                print("   !! FAILED", name, "->", [(t["ref"], t["pad"]) for t in remaining])
                self.failed.append((name, [(t["ref"], t["pad"]) for t in remaining]))
                ok_all = False
                break
            k = targets[path[-1]]
            self.emit(path, name, nid, w, legal)
            tree |= set(path)
            tree |= remaining[k]["states"]
            # path cells on both layers at vias are legal tree points as well
            remaining.pop(k)
            legal = self.grid.legal(r, nid)        # own new copper is same-net -> still legal
        return ok_all

    def emit(self, path, name, nid, w, legal):
        pts = [(s // N, (s % N) % NX, (s % N) // NX) for s in path]
        # split by layer
        runs = []
        cur = [pts[0]]
        for p in pts[1:]:
            if p[0] != cur[-1][0]:
                runs.append(cur)
                # via at this x,y
                self.add_via(p[1], p[2], nid)
                cur = [p]
            else:
                cur.append(p)
        runs.append(cur)
        for run in runs:
            if len(run) < 2:
                continue
            simp = straighten(run, legal)
            for a, b in zip(simp, simp[1:]):
                self.add_track(a, b, nid, w)

    def add_track(self, a, b, nid, w):
        l, ax, ay = a
        _, bx, by = b
        t = pcbnew.PCB_TRACK(self.board)
        t.SetStart(GP.P(ax * G, ay * G))
        t.SetEnd(GP.P(bx * G, by * G))
        t.SetWidth(GP.mm(w))
        t.SetLayer(pcbnew.F_Cu if l == 0 else pcbnew.B_Cu)
        t.SetNet(self.nets[self.name_of(nid)])
        self.board.Add(t)
        self.grid.add("seg", (ax * G, ay * G, bx * G, by * G, w / 2), nid, [l])
        self.tracks += 1

    def add_via(self, ix, iy, nid):
        if not hasattr(self, "via_pts"):
            self.via_pts = []
        for (jx, jy, jn) in self.via_pts:
            if jn == nid and self.name_of(nid) == "GND" and math.hypot(jx - ix, jy - iy) * G < 0.8:
                return
        self.via_pts.append((ix, iy, nid))
        v = pcbnew.PCB_VIA(self.board)
        v.SetPosition(GP.P(ix * G, iy * G))
        v.SetDrill(GP.mm(VIA_DRILL))
        v.SetWidth(GP.mm(VIA_D))
        v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
        v.SetNet(self.nets[self.name_of(nid)])
        self.board.Add(v)
        self.grid.add("circle", (ix * G, iy * G, VIA_D / 2), nid, [0, 1])
        self.vias += 1

    def name_of(self, nid):
        if not hasattr(self, "_rev"):
            self._rev = {v: k for k, v in self.netid.items()}
        return self._rev[nid]

    def add_mm_track(self, name, layer, a, b, w):
        t = pcbnew.PCB_TRACK(self.board)
        t.SetStart(GP.P(*a)); t.SetEnd(GP.P(*b))
        t.SetWidth(GP.mm(w))
        t.SetLayer(pcbnew.F_Cu if layer == 0 else pcbnew.B_Cu)
        t.SetNet(self.nets[name])
        self.board.Add(t)
        self.grid.add("seg", (a[0], a[1], b[0], b[1], w / 2), self.netid[name], [layer])
        self.tracks += 1

    def add_mm_via(self, name, x, y):
        self.add_via(int(round(x / G)), int(round(y / G)), self.netid[name])

    def bus(self, name, paths, vias):
        for layer, pts in paths:
            for a, b in zip(pts, pts[1:]):
                self.add_mm_track(name, layer, a, b, D.BUS_WIDTH)
        for x, y in vias:
            self.add_mm_via(name, x, y)

    def stitch_gnd(self):
        """Via next to every SMD GND pad, plus a coarse stitching lattice tying F/B pours."""
        nid = self.netid["GND"]
        r_t = self.grid.radius(0.5 / 2)
        added = 0
        for pad, nn, kind, geom, layers in self.pads:
            if nn != "GND" or layers != [0]:
                continue
            legal_t = self.grid.legal(r_t, nid)
            lv = self.grid.legal(self.via_r, nid)
            if kind == "rect":
                cx, cy = (geom[0] + geom[2]) / 2, (geom[1] + geom[3]) / 2
            elif kind == "circle":
                cx, cy = geom[0], geom[1]
            else:
                cx, cy = (geom[0] + geom[2]) / 2, (geom[1] + geom[3]) / 2
            ci, cj = int(round(cx / G)), int(round(cy / G))
            best = None
            for rad in range(2, 14):
                for dj in range(-rad, rad + 1):
                    for di in range(-rad, rad + 1):
                        if max(abs(di), abs(dj)) != rad:
                            continue
                        ix, iy = ci + di, cj + dj
                        if not (0 <= ix < NX and 0 <= iy < NY):
                            continue
                        idx = iy * NX + ix
                        if not (lv[0][idx] and lv[1][idx]):
                            continue
                        # straight track pad-centre -> via must be legal
                        steps = max(abs(di), abs(dj))
                        ok = True
                        for k in range(steps + 1):
                            jx = ci + round(di * k / steps); jy = cj + round(dj * k / steps)
                            if not legal_t[0][jy * NX + jx]:
                                ok = False
                                break
                        if ok:
                            d = math.hypot(di, dj)
                            if best is None or d < best[0]:
                                best = (d, ix, iy)
                if best:
                    break
            if best:
                _, ix, iy = best
                self.add_track((0, ci, cj), (0, ix, iy), nid, 0.5)
                self.add_via(ix, iy, nid)
                added += 1
            else:
                print("   !! no stitch via for", pad.GetParentFootprint().GetReference(), pad.GetNumber())
        # a single row of stitching vias around the board edge (ties the two pours together)
        lv = self.grid.legal(self.via_r, nid)
        arr = self.grid.maps[self.via_r]
        edge = 0
        inset = int(round(2.286 / G))
        step = int(round(7.62 / G))
        pts = []
        for ix in range(inset + step // 2, NX - inset, step):
            pts += [(ix, inset), (ix, NY - 1 - inset)]
        for iy in range(inset + step // 2, NY - inset, step):
            pts += [(inset, iy), (NX - 1 - inset, iy)]
        for ix, iy in pts:
            idx = iy * NX + ix
            if not (lv[0][idx] and lv[1][idx]):
                continue
            win0 = arr[0, max(0, iy - 3):iy + 4, max(0, ix - 3):ix + 4]
            win1 = arr[1, max(0, iy - 3):iy + 4, max(0, ix - 3):ix + 4]
            if np.all((win0 == 0) | (win0 == nid)) and np.all((win1 == 0) | (win1 == nid)):
                self.add_via(ix, iy, nid)
                lv = self.grid.legal(self.via_r, nid)
                edge += 1
        print("GND stitch vias: %d at pads, %d along the edge" % (added, edge))


def add_zones(board, gnd):
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        z = pcbnew.ZONE(board)
        z.SetLayer(layer)
        z.SetNet(gnd)
        z.SetLocalClearance(GP.mm(0.3))
        z.SetMinThickness(GP.mm(0.25))
        z.SetThermalReliefGap(GP.mm(0.5))
        z.SetThermalReliefSpokeWidth(GP.mm(0.5))
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
        z.SetAssignedPriority(0)
        ol = z.Outline()
        ol.NewOutline()
        ins, rr = 0.5, D.CORNER_R - 0.5          # follow the rounded board outline
        W, H = D.BOARD_W, D.BOARD_H
        for (cx, cy, a0) in ((W - D.CORNER_R, D.CORNER_R, -90), (W - D.CORNER_R, H - D.CORNER_R, 0),
                             (D.CORNER_R, H - D.CORNER_R, 90), (D.CORNER_R, D.CORNER_R, 180)):
            for k in range(7):
                a = math.radians(a0 + 15 * k)
                ol.Append(GP.mm(OX + cx + rr * math.cos(a)), GP.mm(OY + cy + rr * math.sin(a)))
        board.Add(z)
    # SMD GND pads: solid connection (reflow-friendly, never starved); THT keeps thermal reliefs
    for fp in board.GetFootprints():
        for pad in fp.Pads():
            if pad.GetNetname() == "GND" and (pad.GetAttribute() == pcbnew.PAD_ATTRIB_SMD or fp.GetReference() in ("J1", "J2", "J5", "J6", "J7", "J8", "J9", "J10", "J11", "U3", "C1", "C2", "C3", "C5")):
                pad.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())


def main():
    out = os.path.join(GP.PROJ_DIR, D.PROJECT + ".kicad_pcb")
    board, nets = GP.build(out)
    rt = Router(board, nets)
    t0 = time.time()
    rt.bus("GND", D.GND_BUS, D.GND_BUS_VIAS)
    for (x, y) in getattr(D, "EXTRA_GND_VIAS", []):
        rt.add_mm_via("GND", x, y)
    order = list(D.ROUTE_ORDER)
    extra = [n for n in sorted(nets) if n not in order and n != "GND"]
    for name in order + extra:
        if name not in nets:
            continue
        ts = time.time()
        ok = rt.route_net(name)
        if name == "+12V":
            rt.bus("+12V", D.P12_COPY, D.P12_VIAS)
        print("%-10s %s  %.1fs" % (name, "ok" if ok else "FAIL", time.time() - ts), flush=True)
    # module / connector ground pins get a real track as well, so none relies on a thermal spoke alone
    rt.width_override = 0.5
    ok = rt.route_net("GND", only=set(D.GND_LOCAL_PADS))
    rt.width_override = None
    print("GND local  %s" % ("ok" if ok else "FAIL"), flush=True)
    rt.stitch_gnd()
    add_zones(board, nets["GND"])
    pcbnew.SaveBoard(out, board)
    print("tracks %d vias %d failed %s  total %.0fs" % (rt.tracks, rt.vias, rt.failed, time.time() - t0))


if __name__ == "__main__":
    main()



