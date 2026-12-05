"""Stage 2b: site percolation with biologically-ordered node removal.
For each donor: build a kNN tissue graph, then fragment it by removing cells
in different orders and locate the collapse fraction f_c.
Reading: if a biologically-ordered curve collapses EARLIER than random
(lower f_c), the removed cells were structurally load-bearing (targeted-attack-like).
"""
import numpy as np, pandas as pd, os
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

OUT = r"C:\Users\otuya\Doubao\chats\2026-11-30\new-chat-5\rev_work"
df = pd.read_parquet(os.path.join(OUT, "seaad_cells.parquet"))

ROMAN = {"Braak 0":0,"Braak I":1,"Braak II":2,"Braak III":3,"Braak IV":4,"Braak V":5,"Braak VI":6}
df["braak_n"] = df["braak"].map(ROMAN)

M = 20000          # cells per donor per graph
K = 6              # neighbours
STEPS = np.arange(0.0, 0.92, 0.03)

def giant_fraction(edges, mask, n_kept):
    m = mask[edges[0]] & mask[edges[1]]
    e = edges[:, m]
    if e.shape[1] == 0:
        return 1.0 / max(n_kept, 1)
    nodes, inv = np.unique(e.ravel(), return_inverse=True)
    half = e.shape[1]
    adj = coo_matrix((np.ones(half), (inv[:half], inv[half:])),
                     shape=(len(nodes), len(nodes)))
    _, lab = connected_components(adj, directed=False)
    return np.bincount(lab).max() / n_kept

def curve(edges, order, n):
    L = np.empty(len(STEPS))
    for s, f in enumerate(STEPS):
        n_rm = int(round(f * n))
        mask = np.ones(n, bool)
        if n_rm: mask[order[:n_rm]] = False
        L[s] = giant_fraction(edges, mask, n - n_rm)
    return L

def f_cross(L):
    for s in range(1, len(L)):
        if L[s] < 0.5 <= L[s-1]:
            x0, x1 = STEPS[s-1], STEPS[s]
            y0, y1 = L[s-1], L[s]
            return float(x0 + (0.5 - y0) * (x1 - x0) / (y1 - y0))
    return np.nan

rng = np.random.default_rng(20261204)
rows = []
for donor, g in df.groupby("donor"):
    n_all = len(g)
    take = g.sample(n=min(M, n_all), random_state=42)
    xy = take[["x", "y"]].to_numpy(np.float64)
    n = len(take)
    tree = cKDTree(xy)
    d, nb = tree.query(xy, k=K + 1)
    edges = np.vstack([np.repeat(np.arange(n), K), nb[:, 1:].ravel()])
    nn_dist = float(np.median(d[:, 1]))

    def z(v):
        v = np.asarray(v, np.float64)
        sd = v.std()
        return (v - v.mean()) / sd if sd > 0 else v * 0

    syn_z, act_z, blk_z = z(take["syn"]), z(take["act"]), z(take["blank"])

    orders = {
        "syn_low":  np.argsort(syn_z, kind="stable"),
        "syn_high": np.argsort(-syn_z, kind="stable"),
        "act_high": np.argsort(-act_z, kind="stable"),
        "act_low":  np.argsort(act_z, kind="stable"),
        "blank_high": np.argsort(-blk_z, kind="stable"),
        "blank_low":  np.argsort(blk_z, kind="stable"),
    }
    res = {"donor": donor, "n_cells": n_all, "n_graph": n,
           "braak": int(take["braak_n"].iloc[0]) if pd.notna(take["braak_n"].iloc[0]) else np.nan,
           "psp": float(take["psp"].iloc[0]), "nn_dist": nn_dist}

    rand_fc = []
    for rep in range(10):
        perm = rng.permutation(n)
        rand_fc.append(f_cross(curve(edges, perm, n)))
    rand_fc = np.array(rand_fc, float)
    res["fc_random"] = float(np.nanmedian(rand_fc))
    res["fc_random_sd"] = float(np.nanstd(rand_fc))

    for name, od in orders.items():
        res["fc_" + name] = f_cross(curve(edges, od, n))

    for name in orders:
        res["d_" + name] = res["fc_" + name] - res["fc_random"]
    rows.append(res)
    print(donor, res["braak"], "fc_rand %.3f" % res["fc_random"],
          "d_syn_low %+.3f" % res["d_syn_low"], "d_blank_low %+.3f" % res["d_blank_low"], flush=True)

out = pd.DataFrame(rows).sort_values(["braak", "donor"])
out.to_csv(os.path.join(OUT, "seaad_percolation.csv"), index=False)

print("\n=== summary ===")
print(out[["donor","braak","n_graph","nn_dist","fc_random",
           "fc_syn_low","fc_act_high","fc_blank_low","d_syn_low","d_act_high","d_blank_low"]].to_string(index=False))

from scipy.stats import spearmanr
print("\n=== association with Braak (Spearman) ===")
for c in ["fc_random","d_syn_low","d_act_high","d_syn_high","d_blank_low","d_blank_high","nn_dist"]:
    r, p = spearmanr(out["braak"], out[c], nan_policy="omit")
    print(f"{c:14s} rho={r:+.3f}  p={p:.4f}")
print("\n=== association with pseudo-progression score ===")
for c in ["d_syn_low","d_act_high","d_blank_low"]:
    r, p = spearmanr(out["psp"], out[c], nan_policy="omit")
    print(f"{c:14s} rho={r:+.3f}  p={p:.4f}")
print("\nidentifiability check: corr(fc_random, nn_dist) =",
      spearmanr(out["fc_random"], out["nn_dist"]))
print("WROTE", os.path.join(OUT, "seaad_percolation.csv"))
