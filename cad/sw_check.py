import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sw_common import *
sw = app()
res = {}
for n in ("hub_base", "hub_lid", "node_base", "node_lid"):
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "parts", n + ".SLDPRT")
    err, warn = I4(), I4()
    doc = sw.OpenDoc6(p, 1, 1, "", err, warn)
    box = doc.GetPartBox(True)
    mp = doc.Extension.CreateMassProperty
    res[n] = {"box_mm": [round(v * 1000, 1) for v in box], "volume_cm3": round(mp.Volume * 1e6, 1)}
    sw.CloseDoc(doc.GetTitle)
print(json.dumps(res, indent=1))
