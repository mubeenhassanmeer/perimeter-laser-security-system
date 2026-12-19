"""Beam link budget + coded-detection simulation for the perimeter node (rev A).

Part 1  optical link budget vs distance (retroreflector return) -> detector voltage swing
Part 2  16-bit LFSR synchronous detection on the CH32V003 10-bit ADC, Monte-Carlo
        (noise, 100 Hz lamp flicker, sunlight offset) -> detection time and false-alarm rate

Every assumption is listed in ASSUMPTIONS and printed in the report. Items marked VERIFY must be
measured on the first boards (the PT334-6C datasheet could not be fetched, the -6B sibling sheet
was used for the responsivity scale).
"""
import json, os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "results")
os.makedirs(OUT, exist_ok=True)
rng = np.random.default_rng(7)

ASSUMPTIONS = {
    "laser_power_mW": 5.0, "laser_divergence_mrad_full": 1.5,
    "led_intensity_mW_per_sr_at_100mA": 40.0, "led_half_angle_deg": 10.0,
    "led_collimator_dia_mm": 40.0, "led_collimator_focal_mm": 60.0,
    "retro_diameter_mm": 75.0, "retro_efficiency": 0.5, "retro_return_half_angle_mrad": 2.0,
    "receiver_aperture_area_mm2": 7.0,
    "pt334_Ic_mA_at_1mW_cm2_VERIFY": 0.5, "pull_up_ohm": 4700.0, "vcc": 5.0, "adc_bits": 10,
    "chip_rate_hz": 1000, "adc_samples_per_chip": 8, "adc_noise_lsb_rms": 1.0,
    "flicker_100hz_mV": 15.0, "sun_offset_mV": 0.0,
}
A = ASSUMPTIONS


def detector_swing(dist_m, source):
    """Voltage swing (V) at the PT334 collector for the ON state, small-signal (linear) estimate."""
    ra = A["retro_diameter_mm"] * 1e-3 / 2
    a_retro = np.pi * ra ** 2
    eta = A["retro_efficiency"]
    theta = A["retro_return_half_angle_mrad"] * 1e-3
    if source == "laser":
        p = A["laser_power_mW"] * 1e-3
        div = A["laser_divergence_mrad_full"] * 1e-3
        spot_r = div / 2 * dist_m + 0.002
        p_in = p * min(1.0, a_retro / (np.pi * spot_r ** 2))
    else:
        d = A["led_collimator_dia_mm"] * 1e-3
        f = A["led_collimator_focal_mm"] * 1e-3
        src_size = 5e-3                                   # 5 mm LED die + lens image
        half_div = src_size / 2 / f                       # rad, from source size over focal length
        led_I = A["led_intensity_mW_per_sr_at_100mA"] * 1e-3
        p_led = led_I * np.pi * np.deg2rad(A["led_half_angle_deg"]) ** 2    # total radiated power
        p_col = p_led * min(1.0, (d / 2) ** 2 / (f * np.tan(np.deg2rad(A["led_half_angle_deg"]))) ** 2)
        spot_r = half_div * dist_m + d / 2
        p_in = p_col * min(1.0, a_retro / (np.pi * spot_r ** 2))
    p_ret = eta * p_in
    ret_r = theta * dist_m + ra
    e_rx = p_ret / (np.pi * ret_r ** 2)                   # W/m2 at the receiver
    ic = A["pt334_Ic_mA_at_1mW_cm2_VERIFY"] * 1e-3 * (e_rx / 10.0)   # 1 mW/cm2 = 10 W/m2
    return min(A["vcc"] - 0.2, ic * A["pull_up_ohm"]), e_rx


def lfsr_bits(n, seed=0xACE1):
    s = seed
    out = []
    for _ in range(n):
        out.append(s & 1)
        bit = ((s >> 0) ^ (s >> 2) ^ (s >> 3) ^ (s >> 5)) & 1     # x^16+x^14+x^13+x^11+1
        s = (s >> 1) | (bit << 15)
    return np.array(out)


def run_link(swing_v, n_chips, beam_present, seed_off=0):
    lsb = A["vcc"] / 2 ** A["adc_bits"]
    code = lfsr_bits(n_chips + 16)[seed_off:seed_off + n_chips]
    t = (np.arange(n_chips) + 0.5) / A["chip_rate_hz"]
    sig = swing_v * code * (1.0 if beam_present else 0.0)
    base = A["sun_offset_mV"] * 1e-3 + A["flicker_100hz_mV"] * 1e-3 * np.sin(2 * np.pi * 100 * t + rng.uniform(0, 6.28))
    noise = rng.normal(0, A["adc_noise_lsb_rms"] * lsb / np.sqrt(A["adc_samples_per_chip"]), n_chips)
    x = sig + base + noise
    x = np.round(x / lsb) * lsb
    return code, x


def window_stat(code, x, win=16):
    """Correlation of the ADC chips with the expected +/-1 sequence over one LFSR window."""
    c = 2.0 * code - 1.0
    k = np.ones(win)
    return np.convolve(x * c, k, mode="valid") / win


def main():
    dist = np.arange(1, 61)
    rows = {}
    plt.figure(figsize=(7, 4))
    for src, lab in (("laser", "650 nm laser 5 mW (prototype)"), ("led", "940 nm LED + 40 mm collimator")):
        sw = np.array([detector_swing(d, src)[0] for d in dist])
        rows[src] = sw
        plt.semilogy(dist, sw * 1e3, label=lab)
    lsb_mV = A["vcc"] / 2 ** A["adc_bits"] * 1e3
    plt.axhline(lsb_mV, color="gray", ls="--", label="1 ADC LSB (%.1f mV)" % lsb_mV)
    plt.axhline(A["flicker_100hz_mV"], color="red", ls=":", label="assumed lamp flicker")
    plt.xlabel("beam length one way (m)"); plt.ylabel("detector swing (mV)"); plt.grid(True, which="both", alpha=.3)
    plt.legend(fontsize=7); plt.title("Detector swing vs distance"); plt.tight_layout()
    plt.savefig(os.path.join(OUT, "link_budget.png"), dpi=160); plt.close()

    # detection simulation at several distances
    res = {}
    plt.figure(figsize=(7, 4))
    for src in ("laser", "led"):
        for d in (5, 10, 20, 40):
            sw, e = detector_swing(d, src)
            res.setdefault(src, {})[d] = {"swing_mV": round(sw * 1e3, 3), "irradiance_W_m2": float(e)}
    # threshold at half of the swing; detection time and false alarm using the laser at 20 m
    swing = detector_swing(20, "laser")[0]
    n = 40000
    code, x_ok = run_link(swing, n, True)
    _, x_cut = run_link(swing, n, False, 0)
    s_ok = window_stat(code, x_ok); s_cut = window_stat(code, x_cut)
    thr = 0.5 * swing / 2          # expected stat is swing/2 (half the chips are ones)
    fa = np.mean(s_ok < thr)
    miss = np.mean(s_cut >= thr)
    # intrusion timing: beam blocked at t=0.5 s; alarm after 5 consecutive failing windows
    code_t, x_t = run_link(swing, 2000, True)
    x_t[500:] = x_t[500:] - swing * code_t[500:]           # beam removed
    s_t = window_stat(code_t, x_t)
    fail = s_t < thr
    run = 0; t_alarm = None
    for i, f in enumerate(fail):
        run = run + 1 if f else 0
        if run >= 5 and i + 15 >= 500:
            t_alarm = (i + 16) - 500
            break
    plt.figure(figsize=(7, 3.6))
    plt.plot(np.arange(len(s_t)) + 16, s_t * 1e3, lw=.8)
    plt.axhline(thr * 1e3, color="r", ls="--", label="threshold")
    plt.axvline(500, color="k", ls=":", label="beam blocked")
    plt.xlabel("chip index (1 chip = 1 ms)"); plt.ylabel("correlation (mV)"); plt.legend(); plt.tight_layout()
    plt.savefig(os.path.join(OUT, "detection_trace.png"), dpi=160); plt.close()

    summary = {
        "assumptions": ASSUMPTIONS, "detector_swing": res,
        "laser_20m_swing_mV": round(swing * 1e3, 2),
        "window_stat_false_alarm_rate_per_window": float(fa), "window_stat_miss_rate_per_window": float(miss),
        "intrusion_alarm_latency_ms_from_block": t_alarm,
        "max_range_laser_m": int(dist[np.where(rows["laser"] * 1e3 > 4 * lsb_mV)[0].max()]) if (rows["laser"] * 1e3 > 4 * lsb_mV).any() else 0,
        "max_range_led_collimated_m": int(dist[np.where(rows["led"] * 1e3 > 4 * lsb_mV)[0].max()]) if (rows["led"] * 1e3 > 4 * lsb_mV).any() else 0,
    }
    json.dump(summary, open(os.path.join(OUT, "beam_link_summary.json"), "w"), indent=2)
    print(json.dumps({k: v for k, v in summary.items() if k != "assumptions"}, indent=2))


if __name__ == "__main__":
    main()
