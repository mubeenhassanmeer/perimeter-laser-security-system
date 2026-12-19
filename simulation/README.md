# Simulation

`beam_link_sim.py` runs a link budget and a coded-detection Monte-Carlo for the beam node. Assumptions are printed in `results/beam_link_summary.json`. The phototransistor responsivity uses the PT334-6B sibling sheet and is marked VERIFY.

![link budget](../docs/images/sim_link_budget.png)
![detection](../docs/images/sim_detection_trace.png)

| Result (laser 5 mW, 75 mm retroreflector, 20 m one way) | Value |
|---|---|
| Detector swing | 31 mV (about 6 ADC steps) |
| Useful range (swing above 4 ADC steps) | 30 m laser, 1 m for a bare LED with a 40 mm collimator |
| Single-window decision error at threshold = half swing | 5.1 % false alarm per 16-chip window, 0.2 % miss; firmware holds 100 ms before INTRUSION, so these single-window errors are filtered |
| Statistic falls below threshold after a block | about 8 ms |

Conclusion: the prototype with the laser module works to about 30 m on paper. A 940 nm LED needs a much better collimator (or a lens on the receiver and a gain stage) before it is usable, so the laser stays the default emitter until measured otherwise.

## Hub power budget
`hub_power_budget.py`: with 8 nodes the standby load is about 0.25 A on the bus (about 23 h on a 7 Ah battery, 80 % usable); 16 nodes gives about 14 h. Peak with the siren and the modem transmitting is about 2.1 A, inside the 3 A of the LM2596. Node and modem currents are assumed values.

![runtime](../docs/images/sim_hub_runtime.png)

`make_gif.py` renders `docs/video/beam_detection.gif`.
