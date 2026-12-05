"""Paper 2 - stage 3: sensitivity of the severance price to graph construction."""
import os, json
import numpy as np, pandas as pd, networkx as nx
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

OUT = r"C:\Users\otuya\Doubao\chats\2026-11-30\new-chat-5\rev_work"
cells = pd.read_parquet(os.path.join(OUT, "seaad_cells.parquet"))
rng = np.random.default_rng(31)
DONORS = ["H20.33.001", "H20.33.004", "H21.33.023", "H21.33.025", "H20.33.040"]
QS = [0.2, 0.35, 0.5, 0.65, 0.8]

def comp(edges, keep, nk):
    m = keep[edges[0]] & keep[edges[1]]; e = edges[:, m]
    if e.shape[1] == 0: return 1.0
    nodes, inv = np.unique(e.ravel(), return_inverse=True)
    h = e.shape[1]
    adj = coo_matrix((np.ones(h), (inv[:h], inv[h:])), shape=(len(nodes), len(nodes)))
    _, lab = connected_components(adj, directed=False)
    return float(np.bincount(lab).max()/nk)

rows = []
for donor in DONORS:
    d = cells[cells.donor == donor]
    sub = d.iloc[rng.choice(len(d), 6000, replace=False)]
    xy = sub[["x", "y"]].to_numpy(float); n = len(xy)
    P = xy - xy.mean(0); _, V = np.linalg.eigh(np.cov(P.T)); proj = P @ V[:, -1]
    for k in [4, 6, 8]:
        _, nb = cKDTree(xy).query(xy, k=k+1)
        edges = np.vstack([np.repeat(np.arange(n), k), nb[:, 1:].ravel()])
        G = nx.Graph(); G.add_nodes_from(range(n))
        G.add_weighted_edges_from(((i, int(j), 1) for i in range(n) for j in nb[i, 1:]))
        best = None
        for q in QS:
            thr = np.quantile(proj, q)
            A = np.where(proj <= thr)[0]; B = np.where(proj > thr)[0]
            src, snk = n, n+1
            for i in A: G.add_edge(src, int(i), weight=10**5)
            for i in B: G.add_edge(int(i), snk, weight=10**5)
            val, part = nx.minimum_cut(G, src, snk, capacity="weight")
            PA = [x for x in part[0] if x < n]; PB = set(x for x in part[1] if x < n)
            cut = [x for x in PA if any(y in PB for y in G.neighbors(int(x)))]
            for i in A: G.remove_edge(src, int(i))
            for i in B: G.remove_edge(int(i), snk)
            mass = len(cut)/n
            if best is None or mass < best[0]: best = (mass, k, q, len(cut))
        rows.append(dict(donor=donor, k=k, q=best[2], cells=best[3], mass=best[0]))
        print(donor, k, best, flush=True)

df = pd.DataFrame(rows)
df.to_csv(os.path.join(OUT, "p2_sensitivity.csv"), index=False)
print(df.groupby("k")["mass"].agg(["median", "min", "max"]))
