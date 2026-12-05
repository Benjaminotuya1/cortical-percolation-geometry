"""Stage 7: the disconnection price across all 27 donors, and its size scaling.
Global minimum cut between the left and right margins of each donor section,
at three patch sizes, expressed as a fraction of cells that must be removed.
Outputs: seaad_mincut_all.csv, mincut_stats.json
"""
import os, json, time
import numpy as np, pandas as pd, networkx as nx
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

OUT = r"C:\Users\otuya\Doubao\chats\2026-11-30\new-chat-5\rev_work"
cells = pd.read_parquet(os.path.join(OUT, "seaad_cells.parquet"))
rng = np.random.default_rng(3)
SIZES = [3000, 6000, 12000]
rows = []

def mincut(xy, k=6):
    n = len(xy)
    _, nb = cKDTree(xy).query(xy, k=k+1)
    G = nx.Graph(); G.add_nodes_from(range(n))
    G.add_weighted_edges_from(((i, int(j), 1) for i in range(n) for j in nb[i, 1:]))
    lo, hi = np.percentile(xy[:, 0], [5, 95])
    src, snk = n, n + 1
    for i in np.where(xy[:, 0] <= lo)[0]: G.add_edge(src, int(i), weight=1e6)
    for i in np.where(xy[:, 0] >= hi)[0]: G.add_edge(int(i), snk, weight=1e6)
    val, part = nx.minimum_cut(G, src, snk, capacity="weight")
    A = [x for x in part[0] if x < n]; B = [x for x in part[1] if x < n]
    cutcells = np.array([x for x in A if any(y in B for y in G.neighbors(x))], dtype=int)
    return int(val), len(cutcells), len(A), len(B), cutcells

t0 = time.time()
for donor, d in cells.groupby("donor", observed=True):
    xy_full = d[["x", "y"]].to_numpy(float)
    for n_t in SIZES:
        if len(xy_full) < n_t: continue
        idx = rng.choice(len(xy_full), n_t, replace=False)
        xy = xy_full[idx]
        val, ncut, nA, nB, cc = mincut(xy)
        contig = (max(nA, nB) / (nA + nB))
        rows.append(dict(donor=donor, n=n_t, cut_edges=val, cut_cells=ncut,
                         mass=ncut / n_t, side_balance=contig,
                         brush=np.ptp(xy[cc, 1]) if len(cc) else np.nan))
    print(f"{donor} done  {time.time()-t0:.0f}s", flush=True)

df = pd.DataFrame(rows)
df.to_csv(os.path.join(OUT, "seaad_mincut_all.csv"), index=False)
from scipy.stats import spearmanr
res = {}
for n_t in SIZES:
    s = df[df.n == n_t]
    res[str(n_t)] = dict(n_donors=int(len(s)), mass_median=float(s.mass.median()),
                         mass_q1=float(s.mass.quantile(.25)), mass_q3=float(s.mass.quantile(.75)),
                         mass_min=float(s.mass.min()), mass_max=float(s.mass.max()),
                         cells_median=float(s.cut_cells.median()),
                         edges_median=float(s.cut_edges.median()))
    print(n_t, res[str(n_t)])
rho, p = spearmanr(np.log(df.n), np.log(df.mass))
res["scaling"] = dict(exponent=float(rho), p=float(p), note="slope of log mass vs log n (rank)")
sl = np.polyfit(np.log(df.n), np.log(df.mass), 1)
res["scaling"]["loglog_slope"] = float(sl[0])
print("mass ~ n^%.3f" % sl[0])
with open(os.path.join(OUT, "mincut_stats.json"), "w") as fh:
    json.dump(res, fh, indent=1)
print("wrote seaad_mincut_all.csv, mincut_stats.json")
