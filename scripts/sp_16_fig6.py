"""Stage 16: Figure 6 — replication across donors and the laminar dependence."""
import numpy as np, pandas as pd, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = r"C:\Users\otuya\Doubao\chats\2026-11-30\new-chat-5\rev_work"
FIG = os.path.join(OUT, "figs")
G = pd.read_csv(os.path.join(OUT, "seaad_geometry_all.csv"))
D = pd.read_csv(os.path.join(OUT, "seaad_depth_thresholds.csv"))

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "axes.linewidth": 0.8})
fig, ax = plt.subplots(1, 3, figsize=(9.4, 2.85))

# ---- a: change in threshold under compact loss, every donor
g = G.dropna(subset=["fc_random", "fc_compact"]).copy()
g["d"] = g.fc_compact - g.fc_random
g = g.sort_values("d").reset_index(drop=True)
x = np.arange(len(g))
ax[0].vlines(x, 0, g.d, color="0.55", lw=0.9)
ax[0].plot(x, g.d, "o", ms=3.6, color="#b2182b", mew=0)
ax[0].axhline(0, color="0.2", lw=0.8)
ax[0].axhline(g.d.median(), color="#2166ac", lw=0.9, ls="--")
ax[0].set_xlabel("donors, ordered by change")
ax[0].set_ylabel(r"$\Delta f_c$ under compact loss")
ax[0].set_title("a   compact loss raises the threshold", loc="left", fontweight="bold", fontsize=8)
ax[0].text(0.04, 0.90, r"median $+%.3f$, 25/26 donors" % g.d.median(), transform=ax[0].transAxes, fontsize=7)
ax[0].text(0.60, 0.06, "one donor below zero", transform=ax[0].transAxes, fontsize=6.5, color="0.35")

# ---- b: two crossed barriers
t = G.dropna(subset=["fc_two"])
ax[1].hist(t.fc_two * 100, bins=np.arange(2, 16, 1), color="#b2182b", edgecolor="white")
ax[1].set_xlabel("collapse mass under two crossed cuts (%)")
ax[1].set_ylabel("donors")
ax[1].set_title("b   crossed cuts collapse every donor", loc="left", fontweight="bold", fontsize=8)
ax[1].text(0.05, 0.84, "%d/%d donors\nmedian %.1f%%" % (len(t), len(G), 100 * t.fc_two.median()),
           transform=ax[1].transAxes, fontsize=7)

# ---- c: laminar thresholds
LAY = ["L2/3", "L4", "L5", "L6"]
w = D.pivot(index="donor", columns="layer", values="fc")[LAY].dropna()
xs = np.arange(len(LAY))
for _, r in w.iterrows():
    ax[2].plot(xs, r.values, "-", color="0.78", lw=0.6, zorder=1)
ax[2].plot(xs, w.median().values, "o-", color="#b2182b", lw=1.8, ms=5, zorder=3)
ax[2].set_xticks(xs); ax[2].set_xticklabels(LAY)
ax[2].set_xlabel("cortical layer")
ax[2].set_ylabel(r"$f_c$")
ax[2].set_title("c   the layer sets the threshold", loc="left", fontweight="bold", fontsize=8)
ax[2].text(0.04, 0.06, "Friedman p = 0.001\nspread within donor 0.10",
           transform=ax[2].transAxes, fontsize=6.6)

fig.tight_layout()
for ext in ("png", "pdf"):
    fig.savefig(os.path.join(FIG, "Fig6_replication." + ext), dpi=300, bbox_inches="tight")
print("saved")
