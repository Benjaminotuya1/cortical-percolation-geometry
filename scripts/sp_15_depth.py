"""Stage 15: does the collapse threshold depend on cortical depth?

The interface hypothesis (Section 4.3) says loss concentrated at a steep density gradient
acts as a partial cut, so a single whole-section threshold is an average over compartments
that need not behave alike. Test: build one graph per cortical layer, within donor, at
equal cell number, and compare thresholds.

Layer annotation ("Layer annotation" in obs) is present for 369k of 1.89M cells; this
subset is used and the restriction is reported as a limitation.
"""
import numpy as np, pandas as pd, os, json
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.stats import friedmanchisquare, wilcoxon, spearmanr

OUT = r"C:\Users\otuya\Doubao\chats\2026-11-30\new-chat-5\rev_work"
cells = pd.read_parquet(os.path.join(OUT, "seaad_cells.parquet"), columns=["donor", "braak", "x", "y", "syn"])
dep = pd.read_parquet(os.path.join(OUT, "seaad_depth.parquet"))
df = pd.concat([cells.reset_index(drop=True), dep.reset_index(drop=True)], axis=1)

STEPS = np.arange(0.0, 0.98, 0.02)
rng = np.random.default_rng(77)
REPS = 3
LAYERS = ["L2/3", "L4", "L5", "L6"]

def giant(edges, mask, n_kept):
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
        L[s] = giant(edges, mask, n - rm)
    return L

def f_c(L):
    for s in range(1, len(L)):
        if L[s] < 0.5 <= L[s - 1]:
            if s + 2 < len(L) and L[min(s + 2, len(L) - 1)] >= 0.5:
                continue
            return float(STEPS[s - 1] + (0.5 - L[s - 1]) * (STEPS[s] - STEPS[s - 1]) / (L[s] - L[s - 1]))
    return np.nan

def build(xy, k=6):
    n = len(xy)
    _, nb = cKDTree(xy).query(xy, k=k + 1)
    return np.vstack([np.repeat(np.arange(n), k), nb[:, 1:].ravel()])

rows = []
for donor, g in df.groupby("donor"):
    sub = {ln: g[g.layer == ln] for ln in LAYERS}
    if min(len(v) for v in sub.values()) < 700:
        continue
    n_use = int(min(min(len(v) for v in sub.values()), 2500))
    for ln in LAYERS:
        v = sub[ln].sample(n=n_use, random_state=3)
        xy = v[["x", "y"]].to_numpy(float)
        e = build(xy, 6)
        fc = float(np.median([f_c(curve(e, rng.permutation(n_use), n_use)) for _ in range(REPS)]))
        nn = float(np.median(cKDTree(xy).query(xy, k=2)[0][:, 1]))
        area = (xy[:, 0].max() - xy[:, 0].min()) * (xy[:, 1].max() - xy[:, 1].min())
        rows.append(dict(donor=donor, braak=str(g.braak.iloc[0]), layer=ln, n=n_use,
                         fc=fc, nn_dist=nn, density=n_use / max(area, 1e-9),
                         syn_mean=float(v.syn.mean())))
    print("%-12s n/layer=%4d  " % (donor, n_use) +
          "  ".join("%s %.3f" % (r["layer"], r["fc"]) for r in rows[-4:]), flush=True)

R = pd.DataFrame(rows)
R.to_csv(os.path.join(OUT, "seaad_depth_thresholds.csv"), index=False)

wide = R.pivot(index="donor", columns="layer", values="fc")[LAYERS].dropna()
print("\ndonors with all four layers: %d" % len(wide))
print(wide.describe().round(3).to_string())

fried = friedmanchisquare(*[wide[l] for l in LAYERS])
print("\nFriedman across layers: chi2 = %.2f, p = %.4g" % (fried.statistic, fried.pvalue))
for a, b in [("L2/3", "L6"), ("L2/3", "L5"), ("L4", "L6")]:
    w = wilcoxon(wide[a], wide[b])
    print("%s vs %s: median diff %+.4f, p = %.4g" % (a, b, (wide[b] - wide[a]).median(), w.pvalue))

med = wide.median()
print("\nmedian threshold by layer: " + ", ".join("%s %.3f" % (l, med[l]) for l in LAYERS))
spread = (wide.max(axis=1) - wide.min(axis=1))
print("within-donor spread across layers: median %.3f, max %.3f" % (spread.median(), spread.max()))

ST = {"depth_n_donors": int(len(wide)),
      "depth_friedman_chi2": float(fried.statistic), "depth_friedman_p": float(fried.pvalue),
      "depth_median_by_layer": {l: float(med[l]) for l in LAYERS},
      "depth_spread_median": float(spread.median()), "depth_spread_max": float(spread.max())}
for a, b in [("L2/3", "L6"), ("L2/3", "L5"), ("L4", "L6")]:
    ST["depth_%s_vs_%s_p" % (a.replace("/", ""), b)] = float(wilcoxon(wide[a], wide[b]).pvalue)

num = R.braak.str.replace("Braak ", "").map({"0": 0, "I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6})
for l in LAYERS:
    d = R[R.layer == l].dropna(subset=["fc"])
    rho, p = spearmanr(num.loc[d.index].astype(float), d.fc)
    ST["depth_%s_vs_braak_rho" % l.replace("/", "")] = float(rho)
    ST["depth_%s_vs_braak_p" % l.replace("/", "")] = float(p)
    print("%s f_c vs Braak: rho %+.2f, p %.3f" % (l, rho, p))

json.dump(ST, open(os.path.join(OUT, "depth_stats.json"), "w"), indent=2)
print("\nsaved seaad_depth_thresholds.csv and depth_stats.json")
