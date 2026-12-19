p = "gen_sch.py"
t = open(p, encoding="utf-8").read()
t = t.replace('for pn in ("GND", "+5V", "PWR_FLAG"):', 'for pn in ("GND", "+5V", "+3V3", "PWR_FLAG"):')
i = t.index('enumerate((("BUS_V"'); j = t.index(')):', i)
t = t[:i] + 'enumerate((("GND", 38.1, 370.0), ("+5V", 76.2, 370.0), ("+3V3", 114.3, 370.0)' + t[j:]
t = t.replace('(title "Perimeter Beam Node")', '(title "Perimeter Hub")')
t = t.replace('"Two beam channels, CH32V003 MCU, TPS54202 5 V buck from the 12-14 V bus."', '"19 V adapter, LM2596 charger and 5 V rail, 12 V SLA backup, ESP32-S3 + 4G modem plug-ins."')
t = t.replace('"4-core bus: +V, GND, UP (node to hub), DN (hub to nodes)"', '"Two 4-core node ports, siren switch, two reed loops, lid tamper."')
t = t.replace('(paper "A3")', '(paper "A2")')
t = t.replace('"Perimeter node rev A parts"', '"Perimeter hub rev A parts"')
t = t.replace("def sym_for(ref, fpid):\n    if ref in REF_SYM:", "def sym_for(ref, fpid):\n    if ref in REF_SYM:")
open(p, "w", encoding="utf-8").write(t)
