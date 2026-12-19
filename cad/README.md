# CAD (SolidWorks 2023)

Created by script (`make_boxes.py`, `make_assy.py`, Python + SolidWorks COM): enclosure base and lid for the hub (195 x 120 x 55 mm) and the node (95 x 60 x 32 mm), with M3 screw posts at the PCB mounting holes, and an assembly per box with the KiCad board imported from STEP.

| Hub | Node |
|---|---|
| ![hub](../docs/images/hub_assembly.png) | ![node](../docs/images/node_assembly.png) |

Files: `parts/*.SLDPRT`, `*_assembly.SLDASM`, `step/*.step`. Dimensions come from the board sizes (hub 175 x 100, node 80 x 44) plus 10 mm and 7.5 mm of clearance per side. Checked in SolidWorks: node base volume 37.4 cm3, bounding box 95 x 60 x 32 mm.

Not modelled yet: cable gland holes, gasket groove, the post-head with the laser, receiver tube and reflector bracket, and any motion study (nothing in this product moves).
