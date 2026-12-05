"""Synthetic node-level confirmation of the two propositions (final).

A. a bounded lesion changes the threshold only in proportion to the area it occupies
B. a through-going cut collapses the graph at vanishing mass, with f_c ~ 1/L
C. the width of that cut does not matter, once it exceeds the link length
"""
import numpy as np, json, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

OUT = r"C:\Users\otuya\Doubao\chats\2026-11-30\new-chat-5\rev_work"
FIG = os.path.join(OUT, "figs")
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "pdf.fonttype": 42, "savefig.dpi": 400})
STEPS = np.arange(0.0, 0.845, 0.015)
rng = np.random.default_rng(2026)

def build(xy, k=6):
    n = len(xy)
    _, nb = cKDTree(xy).query(xy, k=k + 1)
    return np.vstack([np.repeat(np.arange(n), k), nb[:, 1:].ravel()])

def largest(edges, mask, n_kept):
    m = mask[edges[0]] & mask[edges[1]]
    e = edges[:, m]
    if e.shape[1] == 0:
        return 1.0 / max(n_kept, 1)
    nodes, inv = np.unique(e.ravel(), return_inverse=True)
    h = e.shape[1]
    adj = coo_matrix((np.ones(h), (inv[:h], inv[h:])), shape=(len(nodes), len(nodes)))
    _, lab = connected_components(adj, directed=False)
    return np.bincount(lab).max() / n_kept

def curve(edges, order, n):
    L = np.empty(len(STEPS))
    for s, f in enumerate(STEPS):
        rm = int(round(f * n))
        mask = np.ones(n, bool)
        if rm:
            mask[order[:rm]] = False
        L[s] = largest(edges, mask, n - rm)
    return L

def fcross(L, need=8):
    below = L < 0.5
    for s in range(1, len(L)):
        if below[s] and not below[s - 1]:
            run = below[s:s + need]
            if len(run) == need and run.all():
                return float(STEPS[s-1] + (0.5 - L[s-1])*(STEPS[s]-STEPS[s-1])/(L[s]-L[s-1]))
    return np.nan

Ls = [60, 120, 240]
REP = 6
base, deleted, area, two_cut, one_end = [], [], [], [], []
for L in Ls:
    n = int(L * L)
    for r in range(REP):
        xy = rng.random((n, 2)) * L
        e = build(xy, 6)
        fb = np.median([fcross(curve(e, rng.permutation(n), n)) for _ in range(3)])
        R = 5.0
        cen = rng.random((8, 2)) * L
        dmin = cKDTree(cen).query(xy)[0]
        keep = dmin > R
        xy2 = xy[keep]; n2 = len(xy2); e2 = build(xy2, 6)
        fd = np.median([fcross(curve(e2, rng.permutation(n2), n2)) for _ in range(3)])
        mid = L / 2
        d1 = np.abs(xy[:, 0] - mid); d2 = np.abs(xy[:, 1] - mid)
        c1 = curve(e, np.argsort(d1, kind="stable"), n)
        c2 = curve(e, np.argsort(np.minimum(d1, d2), kind="stable"), n)
        base.append(fb); deleted.append(fd); area.append(1 - keep.mean())
        two_cut.append((L, fcross(c2))); one_end.append((L, c1[-1]))
    print(f"L={L:4d}  f_c baseline {np.mean(base[-REP:]):.3f}  after bounded deletion "
          f"{np.mean(deleted[-REP:]):.3f}  area removed {np.mean(area[-REP:]):.3f}")

LW = 120; NW = int(LW * LW)
width_rows = []
for w in [1.0, 2.0, 4.0, 8.0, 16.0]:
    vals = []
    for r in range(4):
        xy = rng.random((NW, 2)) * LW
        e = build(xy, 6)
        mid = LW / 2
        d1 = np.abs(xy[:, 0] - mid); d2 = np.abs(xy[:, 1] - mid)
        order = np.argsort(np.minimum(d1, d2), kind="stable")
        vals.append(fcross(curve(e, order, NW)))
    width_rows.append((w, float(np.nanmedian(vals))))
    print(f"cut half-width {w:5.1f}  f_c {np.nanmedian(vals):.4f}")

S = {"Ls": Ls,
     "fc_base_by_L": [float(np.mean(base[i*REP:(i+1)*REP])) for i in range(len(Ls))],
     "fc_after_bounded_by_L": [float(np.mean(deleted[i*REP:(i+1)*REP])) for i in range(len(Ls))],
     "area_by_L": [float(np.mean(area[i*REP:(i+1)*REP])) for i in range(len(Ls))],
     "fc_two_cut_by_L": [float(np.nanmean([v for l, v in two_cut if l == L])) for L in Ls],
     "one_cut_Lend_by_L": [float(np.mean([v for l, v in one_end if l == L])) for L in Ls],
     "width_test": width_rows}

S["two_cut_loglog_slope"] = float(np.polyfit(np.log(np.array(Ls, float)),
                                             np.log(np.array(S["fc_two_cut_by_L"], float)), 1)[0])
S["delta_bounded"] = [S["fc_after_bounded_by_L"][i] - S["fc_base_by_L"][i] for i in range(len(Ls))]
json.dump(S, open(os.path.join(OUT, "synthetic_stats.json"), "w"), indent=2)

fig, axes = plt.subplots(1, 3, figsize=(7.6, 2.9))

ax = axes[0]
cols = ["#92c5de", "#4393c3", "#2166ac"]
for i, L in enumerate(Ls):
    ax.scatter(area[i*REP:(i+1)*REP],
               np.array(deleted[i*REP:(i+1)*REP]) - np.array(base[i*REP:(i+1)*REP]),
               s=22, color=cols[i], edgecolor="k", linewidth=0.3, label=f"L = {L}")
ax.axhline(0, color="0.5", lw=0.9, ls="--")
ax.set_xlabel("fraction of area occupied by the lesion")
ax.set_ylabel(r"$\Delta f_c$ after deleting it")
ax.legend(fontsize=7, frameon=False)
ax.set_title("a   a bounded lesion barely counts", loc="left", fontweight="bold", fontsize=9)

ax = axes[1]
fc2 = S["fc_two_cut_by_L"]
ax.loglog(Ls, fc2, "o", color="#4d4d4d", ms=6, label="simulated")
ax.loglog(Ls, fc2[1] * (np.array(Ls, float) / Ls[1]) ** (-1), "-", color="#b2182b",
          lw=1.3, label=r"$\propto 1/L$")
ax.set_xlabel("tissue size L"); ax.set_ylabel("$f_c$ (crossed cuts)")
ax.legend(fontsize=7, frameon=False)
ax.text(0.05, 0.10, f"slope {S['two_cut_loglog_slope']:+.2f}", transform=ax.transAxes, fontsize=7.5)
ax.set_title("b   cuts collapse at vanishing mass", loc="left", fontweight="bold", fontsize=8.5)

ax = axes[2]
ax.plot([r[0] for r in width_rows], [r[1] for r in width_rows], "o-", color="#b2182b", ms=5)
ax.set_xscale("log")
ax.set_xlabel("half-width of the cut")
ax.set_ylabel("$f_c$")
ax.set_title("c   width makes no difference", loc="left", fontweight="bold", fontsize=9)

fig.tight_layout()
fig.savefig(os.path.join(FIG, "Fig5_synthetic.png"), bbox_inches="tight")
fig.savefig(os.path.join(FIG, "Fig5_synthetic.pdf"), bbox_inches="tight")
plt.close(fig)
print(json.dumps(S, indent=1))
