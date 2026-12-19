"""Animated GIF of the coded detection: beam blocked at 0.5 s, statistic drops, 100 ms hold, INTRUSION."""
import numpy as np, os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from PIL import Image
import io
import beam_link_sim as S
swing = S.detector_swing(20, "laser")[0]
code, x = S.run_link(swing, 1200, True)
x[500:] -= swing * code[500:]
stat = S.window_stat(code, x)
thr = 0.25 * swing
frames = []
for end in range(60, 1180, 40):
    fig, ax = plt.subplots(2, 1, figsize=(6.4, 3.8), sharex=True)
    lo = max(0, end - 300)
    ax[0].plot(np.arange(lo, end), x[lo:end] * 1e3, lw=.7); ax[0].set_ylabel("detector (mV)")
    k = np.arange(len(stat)) + 16
    m = (k > lo) & (k <= end)
    ax[1].plot(k[m], stat[m] * 1e3, lw=.9); ax[1].axhline(thr * 1e3, color="r", ls="--", lw=.8)
    ax[1].set_ylabel("correlation (mV)"); ax[1].set_xlabel("time (ms)")
    below = end > 500 + 100
    ax[0].set_title("beam OK" if end <= 500 else ("BLOCKED, holding 100 ms" if not below else "INTRUSION: siren"),
                    color="g" if end <= 500 else ("darkorange" if not below else "r"))
    plt.tight_layout(); b = io.BytesIO(); plt.savefig(b, format="png", dpi=80); plt.close(fig)
    frames.append(Image.open(io.BytesIO(b.getvalue())).convert("P"))
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "results", "detection.gif")
frames[0].save(out, save_all=True, append_images=frames[1:], duration=120, loop=0)
print(out, os.path.getsize(out))
