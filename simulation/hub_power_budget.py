"""Hub power budget and battery runtime (rev A). Assumptions are listed in the output; items marked ASSUMED are
typical values, not measured. Converter efficiency uses the LM2596 datasheet typical curves (about 80-90 %)."""
import json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results"); os.makedirs(OUT, exist_ok=True)
A = dict(batt_Ah=7.0, batt_usable=0.8, v_bus=13.7, eff_5v=0.82, eff_charger=0.85,
         esp32_avg_A=0.18, modem_idle_A=0.03, modem_peak_A=2.0, modem_alert_s=120,
         node_5v_A=0.045, node_eff=0.85, siren_A=1.0, adapter_V=19.0, adapter_A=3.42)

def node_bus_current(n):
    # each node: 5 V rail load / efficiency, referred to the bus voltage (13.7 V)
    return n * A["node_5v_A"] * 5.0 / (A["node_eff"] * A["v_bus"])

def hub_bus_current():
    p5 = 5.0 * (A["esp32_avg_A"] + A["modem_idle_A"])
    return p5 / (A["eff_5v"] * A["v_bus"])

rows = []
for n in (2, 4, 8, 12, 16):
    i = hub_bus_current() + node_bus_current(n)
    hours = A["batt_Ah"] * A["batt_usable"] / i
    rows.append(dict(nodes=n, standby_bus_A=round(i, 3), runtime_h=round(hours, 1)))
peak5 = 5.0 * (A["esp32_avg_A"] + A["modem_peak_A"]) / (A["eff_5v"] * A["v_bus"])
alarm = hub_bus_current() + node_bus_current(8) + A["siren_A"] + (peak5 - hub_bus_current())
chg_budget = A["adapter_V"] * A["adapter_A"] * A["eff_charger"] / 14.1
res = dict(assumptions=A, runtime=rows, peak_modem_bus_A=round(peak5, 2), alarm_bus_A_8nodes=round(alarm, 2),
           max_charge_A_adapter_limited=round(min(3.0, chg_budget), 2),
           lm2596_5v_limit_A=3.0, port_ptc_hold_A=2.0)
json.dump(res, open(os.path.join(OUT, "hub_power_summary.json"), "w"), indent=2)
n = np.arange(1, 17)
h = [A["batt_Ah"] * A["batt_usable"] / (hub_bus_current() + node_bus_current(k)) for k in n]
plt.figure(figsize=(6.5, 3.6)); plt.plot(n, h, marker="o"); plt.axhline(24, color="r", ls="--", label="24 h target")
plt.xlabel("beam nodes on the bus"); plt.ylabel("battery runtime (h)"); plt.grid(alpha=.3); plt.legend(); plt.tight_layout()
plt.savefig(os.path.join(OUT, "hub_runtime.png"), dpi=160)
print(json.dumps({k: v for k, v in res.items() if k != "assumptions"}, indent=1))
