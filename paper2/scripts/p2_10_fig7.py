# -*- coding: utf-8 -*-
"""Figure 7: separation in three dimensions requires a sheet, not a rod."""
import os
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle

OUT = r"C:\Users\otuya\Doubao\chats\2026-11-30\new-chat-5\rev_work"
FIG = os.path.join(OUT, "figs_p2")
t = pd.read_csv(os.path.join(OUT, "p2_threeD.csv"))

fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.6), gridspec_kw={"width_ratios": [1, 1.15], "wspace": 0.3})

ax = axes[0]
ax.set_title("a  what can separate a block", loc="left", fontsize=8, fontweight="bold")
ax.set_xlim(0, 10); ax.set_ylim(0, 10); ax.axis("off")
ax.add_patch(Rectangle((0.4, 1.4), 8.7, 6.8, fill=False, lw=1.2, ec="#444444", zorder=6))
ax.text(4.9, 8.6, "block of cortex", ha="center", fontsize=6.4, color="#444444")
ax.add_patch(Circle((2.6, 4.9), 0.42, fc="#c44e52", ec="k", lw=0.6, zorder=4))
ax.annotate("", xy=(3.8, 5.8), xytext=(1.7, 6.5),
            arrowprops=dict(arrowstyle="->", lw=0.9, color="#c44e52", connectionstyle="arc3,rad=0.35"))
ax.text(2.6, 3.05, "rod: 5.0% of cells,\nstill connected", ha="center", fontsize=6.2, color="#c44e52")
ax.plot([5.9, 5.9], [1.4, 8.2], color="#2f5d8a", lw=2.6, zorder=6)
ax.text(6.25, 2.55, "sheet: 7.5% of cells,\nsplit in two", ha="left", fontsize=6.0, color="#2f5d8a",
        bbox=dict(fc="white", ec="none", pad=1.2), zorder=4)

ax = axes[1]
ax.set_title("b  same block, three lesions", loc="left", fontsize=8, fontweight="bold")
lab = {"rod": "rod\n(column)", "sheet_y": "sheet parallel\nto surface", "sheet_x": "sheet across\nthe section"}
cols = {"rod": "#c44e52", "sheet_y": "#2f5d8a", "sheet_x": "#4c72b0"}
order = ["rod", "sheet_y", "sheet_x"]
for i, k in enumerate(order):
    v = t[t.lesion == k]
    ax.bar(i, v.giant.median(), width=0.62, color=cols[k], edgecolor="k", lw=0.5)
    ax.errorbar(i, v.giant.median(), yerr=[[v.giant.median() - v.giant.min()], [v.giant.max() - v.giant.median()]],
                fmt="none", ecolor="k", lw=0.8, capsize=2.5)
    ax.text(i, v.giant.max() + 0.035, f"{v.giant.median():.2f}", ha="center", fontsize=6.3)
    ax.text(i, 0.03, f"{100*v.mass.median():.1f}%", ha="center", fontsize=6.0, color="w")
ax.axhline(0.5, color="#8c8c8c", lw=0.8, ls="--")
ax.annotate("bipartition", xy=(2.30, 0.50), xytext=(1.62, 0.80), fontsize=5.8, color="#666666",
            arrowprops=dict(arrowstyle="-", lw=0.6, color="#8c8c8c", shrinkA=2, shrinkB=2), va="center")
ax.set_xticks(range(3)); ax.set_xticklabels([lab[k] for k in order], fontsize=6.2)
ax.set_ylabel("largest component / survivors", fontsize=6.6)
ax.set_ylim(0, 1.12); ax.tick_params(labelsize=6.2)


fig.savefig(os.path.join(FIG, "Fig7_threeD.png"), dpi=350, bbox_inches="tight")
plt.close(fig)
print("Fig7_threeD.png")
