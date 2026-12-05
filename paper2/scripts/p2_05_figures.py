"""Paper 2 - figures."""
import os, json
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.spatial import cKDTree
import networkx as nx

OUT = r"C:\Users\otuya\Doubao\chats\2026-11-30\new-chat-5\rev_work"
FIG = os.path.join(OUT, "figs_p2")
os.makedirs(FIG, exist_ok=True)
plt.rcParams.update({"font.size": 7.5, "axes.linewidth": 0.7, "font.family": "DejaVu Sans",
                     "xtick.major.width": 0.7, "ytick.major.width": 0.7})

b = pd.read_csv(os.path.join(OUT, "p2_price_profile.csv"))
best = b[b.q == -1].copy()
prof = b[b.q > 0]
sw = pd.read_csv(os.path.join(OUT, "p2_sweep.csv"))
sens = pd.read_csv(os.path.join(OUT, "p2_sensitivity.csv"))
mc = pd.read_csv(os.path.join(OUT, "seaad_mincut_all.csv"))
st = json.load(open(os.path.join(OUT, "p2_price_stats.json")))

# ---------- Figure 1: the object ----------
fig = plt.figure(figsize=(7.2, 2.5))
gs = fig.add_gridspec(1, 3, width_ratios=[1, 1, 1.15], wspace=0.38)

cells = pd.read_parquet(os.path.join(OUT, "seaad_cells.parquet"))
d = cells[cells.donor == "H21.33.023"].sample(n=6000, random_state=21)
xy = d[["x", "y"]].to_numpy(float); n = len(xy)
_, nb = cKDTree(xy).query(xy, k=7)
G = nx.Graph(); G.add_nodes_from(range(n))
G.add_weighted_edges_from(((i, int(j), 1) for i in range(n) for j in nb[i, 1:]))
P = xy - xy.mean(0); _, V = np.linalg.eigh(np.cov(P.T)); proj = P @ V[:, -1]
thr = np.quantile(proj, 0.5)
A = np.where(proj <= thr)[0]; B = np.where(proj > thr)[0]
src, snk = n, n + 1
for i in A: G.add_edge(src, int(i), weight=10**5)
for i in B: G.add_edge(int(i), snk, weight=10**5)
_, part = nx.minimum_cut(G, src, snk, capacity="weight")
PA = set(x for x in part[0] if x < n); PB = set(x for x in part[1] if x < n)
cut = np.array([x for x in PA if any(y in PB for y in G.neighbors(int(x)))])

ax = fig.add_subplot(gs[0, 0])
ax.scatter(xy[np.isin(np.arange(n), list(PA))][::3, 0], xy[np.isin(np.arange(n), list(PA))][::3, 1],
           s=0.25, c="#4c72b0", linewidths=0, rasterized=True)
ax.scatter(xy[np.isin(np.arange(n), list(PB))][::3, 0], xy[np.isin(np.arange(n), list(PB))][::3, 1],
           s=0.25, c="#dd8452", linewidths=0, rasterized=True)
ax.scatter(xy[cut, 0], xy[cut, 1], s=3, c="k", linewidths=0, zorder=5)
ax.set_aspect("equal"); ax.set_xticks([]); ax.set_yticks([])
ax.set_title("a   the cheapest severance", loc="left", fontsize=8, fontweight="bold")
ax.text(0.02, 0.02, f"{len(cut)} cells, {100*len(cut)/n:.2f}% of the section",
        transform=ax.transAxes, fontsize=6.5)

ax = fig.add_subplot(gs[0, 1])
ax.hist(100 * best.mass, bins=np.arange(0.6, 1.45, 0.1), color="#8c8c8c", edgecolor="k", linewidth=0.5)
ax.axvline(100 * best.mass.median(), color="k", ls="--", lw=0.9)
ax.set_xlabel("price of severance (% of cells)")
ax.set_ylabel("donors")
ax.set_title("b   27 donors", loc="left", fontsize=8, fontweight="bold")
ax.text(0.03, 0.93, f"median {100*best.mass.median():.2f}%\nIQR {100*best.mass.quantile(.25):.2f}\u2013{100*best.mass.quantile(.75):.2f}%",
        transform=ax.transAxes, fontsize=6.5, va="top")

ax = fig.add_subplot(gs[0, 2])
vals = [best.giant_random.median(), best.giant_disc.median(), best.giant_after.median()]
labs = ["random", "compact\ndisc", "severance"]
cols = ["#bbbbbb", "#bbbbbb", "#c44e52"]
ax.bar(range(3), vals, color=cols, edgecolor="k", linewidth=0.5, width=0.62)
ax.axhline(0.5, color="k", lw=0.6, ls=":")
for i, v in enumerate(vals): ax.text(i, v + 0.03, f"{v:.2f}", ha="center", fontsize=7)
ax.set_xticks(range(3)); ax.set_xticklabels(labs)
ax.set_ylabel("largest component / survivors"); ax.set_ylim(0, 1.12)
ax.text(0.5, -0.30, "all three remove the same number of cells",
        transform=ax.transAxes, ha="center", fontsize=6.3, color="#555555")
ax.set_title("c   equal mass, unequal consequence", loc="left", fontsize=8, fontweight="bold")
fig.savefig(os.path.join(FIG, "Fig1_concept.png"), dpi=350, bbox_inches="tight")
plt.close(fig)

# ---------- Figure 2: sweep ----------
fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.6), gridspec_kw={"wspace": 0.3})
ax = axes[0]
STY = {"line": ("#c44e52", "o", "through-going band"), "half": ("#4c72b0", "s", "half-length band"),
       "disc": ("#55a868", "^", "compact disc"), "random": ("#8c8c8c", "d", "random")}
for g, (c, mk, lab) in STY.items():
    s = sw[sw.geom == g].groupby("width_um")[["mass", "giant"]].median()
    ax.plot(100 * s.mass, s.giant, marker=mk, ms=3.4, lw=1.1, color=c, label=lab)
ax.axhline(0.5, color="k", lw=0.6, ls=":")
ax.set_xscale("log")
ax.set_xlabel("mass removed (% of cells)"); ax.set_ylabel("largest component / survivors")
ax.legend(frameon=False, fontsize=6.3, loc="center right")
ax.set_title("a   geometry at matched mass", loc="left", fontsize=8, fontweight="bold")

ax = axes[1]
s = sw[sw.geom == "line"].groupby("width_um")[["mass", "giant"]].median()
ax.plot(s.index, s.giant, marker="o", ms=3.4, lw=1.1, color="#c44e52")
ax.axhline(0.5, color="k", lw=0.6, ls=":")
ax.set_xlabel("band width (\u00b5m)"); ax.set_ylabel("largest component")
ax.set_xscale("log"); ax.set_ylim(0.44, 1.05)
ax.set_xticks([20,40,70,100,200,400,800]); ax.set_xticklabels(["20","40","70","100","200","400","800"])
ax.minorticks_off()
ax2 = ax.twinx(); ax2.plot(s.index, 100 * s.mass, marker="s", ms=3, lw=0.9, color="#8c8c8c", ls="--")
ax2.set_ylabel("mass removed (%)", color="#666666"); ax2.tick_params(axis="y", colors="#666666")
ax.set_title("b   width saturation", loc="left", fontsize=8, fontweight="bold")
fig.savefig(os.path.join(FIG, "Fig2_sweep.png"), dpi=350, bbox_inches="tight")
plt.close(fig)

# ---------- Figure 3: scale and position ----------
fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.5), gridspec_kw={"wspace": 0.32})
ax = axes[0]
s = pd.read_csv(os.path.join(OUT, "p2_scaling.csv")).groupby("n").price.agg(["median", "min", "max"])
ax.errorbar(s.index, 100 * s["median"], yerr=[100 * (s["median"] - s["min"]), 100 * (s["max"] - s["median"])],
            fmt="o", ms=4, lw=1, capsize=2.5, color="#4c72b0")
z = np.polyfit(np.log(s.index), np.log(s["median"]), 1)
xx = np.linspace(s.index.min(), s.index.max(), 50)
ax.plot(xx, 100 * np.exp(np.polyval(z, np.log(xx))), lw=0.9, ls="--", color="k")
ax.set_xscale("log"); ax.set_yscale("log")
ax.set_xlabel("cells in patch"); ax.set_ylabel("price (% of cells)")
ax.text(0.03, 0.1, f"slope {z[0]:.2f}  (\u22121/2 expected)", transform=ax.transAxes, fontsize=6.8)
ax.set_title("a   price falls as 1/L", loc="left", fontsize=8, fontweight="bold")

ax = axes[1]
q = [0.2, 0.35, 0.5, 0.65, 0.8]
med = [100 * prof[prof.q == qq].mass.median() for qq in q]
lo = [100 * prof[prof.q == qq].mass.quantile(.25) for qq in q]
hi = [100 * prof[prof.q == qq].mass.quantile(.75) for qq in q]
ax.errorbar(q, med, yerr=[np.array(med) - np.array(lo), np.array(hi) - np.array(med)],
            fmt="o", ms=4, lw=1, capsize=2.5, color="#55a868")
ax.set_xlabel("position of the cut (quantile along the section)")
ax.set_ylabel("price (% of cells)"); ax.set_ylim(0.6, 1.7)
ax.set_title("b   where you cut barely matters", loc="left", fontsize=8, fontweight="bold")
fig.savefig(os.path.join(FIG, "Fig3_scale_position.png"), dpi=350, bbox_inches="tight")
plt.close(fig)

# ---------- Figure 4: construction sensitivity ----------
fig, ax = plt.subplots(figsize=(3.4, 2.6))
g = sens.groupby("k").mass.agg(["median", "min", "max"])
ax.errorbar(g.index, 100 * g["median"], yerr=[100 * (g["median"] - g["min"]), 100 * (g["max"] - g["median"])],
            fmt="o", ms=4.5, lw=1, capsize=3, color="#c44e52")
ax.axhline(46.4, color="#8c8c8c", lw=0.9, ls="--")
ax.text(4.05, 50, "random removal, 46.4%", fontsize=6.2, color="#666666")
ax.set_yscale("log"); ax.set_ylim(0.5, 80); ax.set_xlim(3.5, 8.5)
ax.set_xticks([4, 6, 8])
ax.text(3.62, 0.57, "severance is 34-56x cheaper at every k", fontsize=6.2)
ax.set_xlabel("k (neighbours per cell)"); ax.set_ylabel("price (% of cells)")
ax.set_title("price depends on construction;\nthe gap to random loss does not",
             loc="left", fontsize=8, fontweight="bold")
fig.savefig(os.path.join(FIG, "Fig4_sensitivity.png"), dpi=350, bbox_inches="tight")
plt.close(fig)

# ---------- Figure 5: anatomy of the separator ----------
fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.2), gridspec_kw={"wspace": 0.36})
ax = axes[0]
ax.hist(best.elong, bins=12, color="#4c72b0", edgecolor="k", linewidth=0.5)
ax.set_xlabel("elongation of the cut set"); ax.set_ylabel("donors")
ax.set_title("a   a line, not a ring", loc="left", fontsize=8, fontweight="bold")
ax = axes[1]
ax.hist(best.resid_um, bins=12, color="#55a868", edgecolor="k", linewidth=0.5)
ax.set_xlabel("thickness of the cut set (\u00b5m)"); ax.set_ylabel("donors")
ax.set_title("b   tens of micrometres", loc="left", fontsize=8, fontweight="bold")
ax = axes[2]
ax.hist(best.nn_ratio, bins=10, color="#8c8c8c", edgecolor="k", linewidth=0.5)
ax.axvline(1.0, color="k", ls=":")
ax.set_xlabel("cut spacing / section spacing"); ax.set_ylabel("donors")
ax.set_title("c   not a natural seam", loc="left", fontsize=8, fontweight="bold")
fig.savefig(os.path.join(FIG, "Fig5_anatomy.png"), dpi=350, bbox_inches="tight")
plt.close(fig)

# ---------- Figure 6: clinical pricing ----------
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
les = [("plaque", 0.05, 0.05, "point"), ("spherical microinfarct", 0.30, 0.30, "point"),
       ("columnar microinfarct", 2.50, 0.10, "rod"), ("electrode tract", 2.50, 1.27, "rod"),
       ("lacune", 15.0, 5.00, "point"), ("laminar band", 8.00, 0.08, "sheet"),
       ("band crossing a gyrus", 2.50, 0.40, "sheet"), ("territorial infarct", 30.0, 0.50, "sheet")]
fig, ax = plt.subplots(figsize=(4.4, 3.2))
OFF = {"plaque": (8, 3), "spherical microinfarct": (-9, 3), "columnar microinfarct": (-10, -2),
       "electrode tract": (9, 3), "lacune": (7, 4), "laminar band": (8, -1),
       "band crossing a gyrus": (9, -3), "territorial infarct": (2, -14)}
HAL = {"spherical microinfarct": "right", "columnar microinfarct": "right"}
COL = {"point": "#8c8c8c", "rod": "#e0a33a", "sheet": "#c44e52"}
for nm, span, width, kind in les:
    ax.scatter(span, width, s=34, c=COL[kind], edgecolor="k", linewidth=0.5, zorder=5)
    ax.annotate(nm, (span, width), textcoords="offset points", xytext=OFF[nm], fontsize=6.3,
                ha=HAL.get(nm, "left"))
xx = np.logspace(-1.5, 1.6, 100)
for frac, ls in [(0.01, ":"), (0.05, "--"), (0.20, "-.")]:
    ax.plot(xx, frac * 11.0**2 / xx, ls=ls, lw=0.7, color="#999999")
    ax.text(0.075, frac * 11.0**2 / 0.075, f"{int(frac*100)}% of an 11 mm block", fontsize=5.6, color="#777777", va="bottom")
ax.axvline(2.5, color="#4c72b0", lw=0.8)
ax.text(2.58, 4.5e1, "cortical thickness", fontsize=6, color="#4c72b0", rotation=90, va="bottom")
ax.set_xscale("log"); ax.set_yscale("log")
ax.set_xlabel("span of the lesion (mm)"); ax.set_ylabel("width of the lesion (mm)")
ax.set_title("span and shape decide what severs", loc="left", fontsize=8, fontweight="bold", pad=6)
ax.set_xlim(0.03, 100)
ax.legend(handles=[Patch(facecolor="#c44e52", edgecolor="k", label="sheet: severs"),
                   Patch(facecolor="#e0a33a", edgecolor="k", label="rod: severs a section only"),
                   Patch(facecolor="#8c8c8c", edgecolor="k", label="point: nothing")],
          frameon=False, fontsize=6.2, loc="upper center", bbox_to_anchor=(0.5, -0.26), ncol=3)
fig.savefig(os.path.join(FIG, "Fig6_clinical.png"), dpi=350, bbox_inches="tight")
plt.close(fig)
print("figures written to", FIG)
for f in sorted(os.listdir(FIG)): print(" ", f)
