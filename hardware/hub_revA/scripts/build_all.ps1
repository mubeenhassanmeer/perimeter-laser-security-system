# Builds this revision completely: footprints, 3D, schematic, routed PCB, checks, fab files, renders.
# Run from anywhere:  powershell -File scripts\build_all.ps1
$ErrorActionPreference = "Continue"
$d   = Split-Path -Parent $PSScriptRoot
$py  = "C:\Program Files\KiCad\10.0\bin\python.exe"
$cli = "C:\Program Files\KiCad\10.0\bin\kicad-cli.exe"
$name = (Get-ChildItem $d -Filter *.kicad_pro | Select-Object -First 1).BaseName
$pcb = "$d\$name.kicad_pcb"; $sch = "$d\$name.kicad_sch"
New-Item -ItemType Directory -Force "$d\fab\gerbers", "$d\previews" | Out-Null



& $py "$d\scripts\gen_footprints.py"
& $py "$d\scripts\gen_sch.py"
& $py "$d\scripts\route.py" *> "$d\route.log"
Select-String -Path "$d\route.log" -Pattern "FAIL|tracks|Traceback"

& $cli pcb drc --refill-zones --save-board --schematic-parity --format json --severity-all -o "$d\drc.json" $pcb | Out-Null
& $py "$d\scripts\drc_summary.py" "$d\drc.json" 10
& $cli sch erc --format json --severity-all -o "$d\erc.json" $sch | Out-Null
& $py -c "import json,sys;d=json.load(open(sys.argv[1],encoding='utf-8'));print('ERC violations:',sum(len(s['violations']) for s in d['sheets']))" "$d\erc.json"

Push-Location "$d\fab\gerbers"
& $cli pcb export gerbers --layers "F.Cu,B.Cu,F.Paste,B.Paste,F.Silkscreen,B.Silkscreen,F.Mask,B.Mask,Edge.Cuts" --subtract-soldermask -o "./" $pcb | Out-Null
& $cli pcb export drill --generate-map --map-format pdf -o "./" $pcb | Out-Null
Pop-Location
Compress-Archive -Path "$d\fab\gerbers\*" -DestinationPath "$d\fab\$name-gerbers.zip" -Force
& $cli pcb export pos --side front --format csv --units mm --smd-only -o "$d\fab\$name-top-pos.csv" $pcb | Out-Null
& $cli sch export bom --fields 'Reference,Value,Footprint,Description,${QUANTITY}' --labels "Refs,Value,Footprint,Description,Qty" --group-by "Value,Footprint" -o "$d\fab\$name-BOM.csv" $sch | Out-Null
& $cli sch export pdf -o "$d\fab\$name-schematic.pdf" $sch | Out-Null
& $cli pcb export pdf --layers "F.Fab,F.SilkS,Edge.Cuts" --mode-single -o "$d\fab\$name-front-assembly.pdf" $pcb 2>$null | Out-Null
& $cli pcb export pdf --layers "B.Fab,B.SilkS,Edge.Cuts" --mirror --mode-single -o "$d\fab\$name-back-assembly.pdf" $pcb 2>$null | Out-Null

& $cli pcb render --side top    --width 1600 --height 1100 --quality high -o "$d\previews\top.png"    $pcb 2>$null | Out-Null
& $cli pcb render --side bottom --width 1600 --height 1100 --quality high -o "$d\previews\bottom.png" $pcb 2>$null | Out-Null
& $cli pcb render --width 1600 --height 1100 --quality high --rotate "-55,0,30" --perspective -o "$d\previews\iso_front.png" $pcb 2>$null | Out-Null
& $cli pcb render --side bottom --width 1600 --height 1100 --quality high --rotate "55,0,-30" --perspective -o "$d\previews\iso_back.png" $pcb 2>$null | Out-Null
"done: $name"


