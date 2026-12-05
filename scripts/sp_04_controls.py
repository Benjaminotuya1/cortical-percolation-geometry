"""Stage 3: gating controls before any modelling.
(a) Moran's I of the synaptic deficit  -> is the deficit even spatially structured?
(b) Sensitivity to mean degree         -> does f_c respond to the parameter it should?
(c) Structured-loss positive control   -> can the estimator detect a real clustered collapse?
(d) Power bound                        -> what effect size can n=27 exclude?
"""
import numpy as np, pandas as pd, os
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.stats import spearmanr

OUT = r"C:\Users\otuya\Doubao\chats\2026-11-30\new-chat-5\rev_work"
df = pd.read_parquet(os.path.join(OUT, "seaad_cells.parquet"))
per = pd.read_csv(os.path.join(OUT, "seaad_percolation.csv"))
STEPS = np.arange(0.0, 0.96, 0.02)
rng = np.random.default_rng(7)

def giant(edges, mask, n_kept):
    m = mask[edges[0]] & mask[edges[1]]
    e = edges[:, m]
    if e.shape[1] == 0: return 1.0 / max(n_kept, 1)
    nodes, inv = np.unique(e.ravel(), return_inverse=True)
    h = e.shape[1]
    adj = coo_matrix((np.ones(h), (inv[:h], inv[h:])), shape=(len(nodes), len(nodes)))
    _, lab = connected_components(adj, directed=False)
    return np.bincount(lab).max() / n_kept

def curve(edges, order, n):
    L = np.empty(len(STEPS))
    for s, f in enumerate(STEPS):
        rm = int(round(f * n)); mask = np.ones(n, bool)
        if rm: mask[order[:rm]] = False
        L[s] = giant(edges, mask, n - rm)
    return L

def f_cross(L):
    for s in range(1, len(L)):
        if L[s] < 0.5 <= L[s-1]:
            return float(STEPS[s-1] + (0.5 - L[s-1]) * (STEPS[s]-STEPS[s-1]) / (L[s]-L[s-1]))
    return np.nan

def build(xy, k):
    n = len(xy)
    _, nb = cKDTree(xy).query(xy, k=k+1)
    return np.vstack([np.repeat(np.arange(n), k), nb[:, 1:].ravel()])

def morans_i(z, xy, k=6):
    n = len(z)
    _, nb = cKDTree(xy).query(xy, k=k+1)
    zc = z - z.mean()
    num = 0.0
    for j in range(1, k+1):
        num += float(np.sum(zc * zc[nb[:, j]]))
    return (n / (n * k)) * (num / float(np.sum(zc**2)))

print("=== (a) Moran's I of synaptic deficit, per donor ===")
rows = []
for donor, g in df.groupby("donor"):
    t = g.sample(n=min(20000, len(g)), random_state=42)
    xy = t[["x", "y"]].to_numpy(float)
    brain = t["syn"].to_numpy(float) / np.maximum(t["total"].to_numpy(float), 1)
    brain_z = (brain - brain.mean()) / brain.std()
    mi = morans_i(brain_z, xy)
    bl = t["blank"].to_numpy(float) / np.maximum(t["total"].to_numpy(float), 1)
    bl_z = (bl - bl.mean()) / (bl.std() if bl.std() > 0 else 1)
    mi_blank = morans_i(bl_z, xy) if bl.std() > 0 else np.nan
    rows.append({"donor": donor, "moran_brain": mi, "moran_blank": mi_blank})
mi_df = pd.DataFrame(rows)
mi_df = mi_df.merge(per[["donor","braak"]], on="donor", how="left")
print(mi_df.sort_values("braak").to_string(index=False))
print("\nmedian Moran brain %.4f | blank %.4f" % (mi_df.moran_brain.median(), mi_df.moran_blank.median()))
print("spearman(moran_brain, braak):", spearmanr(mi_df.braak, mi_df.moran_brain, nan_policy="omit"))
mi_df.to_csv(os.path.join(OUT, "seaad_moran.csv"), index=False)

print("\n=== (b) sensitivity to mean degree (one donor) ===")
t = df[df.donor == "H21.33.023"].sample(n=20000, random_state=1)
xy = t[["x","y"]].to_numpy(float); n = len(t)
for k in [4, 5, 6, 8, 10, 12]:
    e = build(xy, k)
    fc = np.median([f_cross(curve(e, rng.permutation(n), n)) for _ in range(5)])
    print(f"  k={k:2d}  mean_degree={k}  f_c={fc:.3f}")

print("\n=== (c) structured-loss positive control ===")
print("    remove cells nearest to cluster centres (plaque-like loss), varying radius")
xy = t[["x","y"]].to_numpy(float); n = len(t)
e = build(xy, 6)
d_self, nb = cKDTree(xy).query(xy, k=7)
print("    median nn dist %.2f um" % np.median(d_self[:,1]))
centres_idx = rng.choice(n, size=60, replace=False)
C = xy[centres_idx]
for r in [0, 25, 50, 75, 100, 150, 200, 300]:
    if r == 0:
        fc = np.median([f_cross(curve(e, rng.permutation(n), n)) for _ in range(5)])
    else:
        dd, _ = cKDTree(C).query(xy)
        order = np.argsort(dd, kind="stable")   # closest to plaques removed first
        fc = f_cross(curve(e, order, n))
    print(f"    cluster radius {r:4d} um -> f_c = {fc:.3f}")

print("\n=== (d) power bound from observed scatter ===")
r, p = spearmanr(per.braak, per.d_per if "d_per" in per else per.d_syn_low, nan_policy="omit")
r, p = spearmanr(per.braak, per.d_syn_low, nan_policy="omit")
boot = []
for _ in range(5000):
    i = rng.integers(0, len(per), len(per))
    rr = spearmanr(per.braak.values[i], per.d_syn_low.values[i]).statistic
    if np.isfinite(rr): boot.append(rr)
lo, hi = np.percentile(boot, [2.5, 97.5])
print(f"  rho = {r:+.3f}  p = {p:.3f}   95% bootstrap CI [{lo:+.3f}, {hi:+.3f}]")
print("  -> correlations stronger than |rho| ~ 0.4-0.5 are excluded; smaller effects are not.")
