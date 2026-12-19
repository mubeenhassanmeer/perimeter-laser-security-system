import json, sys, collections
d = json.load(open(sys.argv[1], encoding="utf-8"))
v = d.get("violations", [])
u = d.get("unconnected_items", [])
p = d.get("schematic_parity", [])
print("violations:", collections.Counter((x["type"], x["severity"]) for x in v))
print("unconnected:", len(u), " parity:", len(p))
for x in v[:int(sys.argv[2]) if len(sys.argv) > 2 else 25]:
    print("-", x["severity"], x["type"], "|", " || ".join(i["description"] + " @(%.2f,%.2f)" % (i["pos"]["x"] - 100, i["pos"]["y"] - 60) for i in x["items"]))
for x in u[:15]:
    print("- UNCONNECTED", " || ".join(i["description"] + " @(%.2f,%.2f)" % (i["pos"]["x"] - 100, i["pos"]["y"] - 60) for i in x["items"]))
for x in p[:15]:
    print("- PARITY", x["type"], x["description"], [i["description"] for i in x["items"]])
