"""Paper 2 - stage 4: size scaling of the balanced severance price."""
import os, json
import numpy as np, pandas as pd, networkx as nx
from scipy.spatial import cKDTree

OUT = r"C:\Users\otuya\Doubao\chats\2026-11-30\new-chat-5\rev_work"
cells = pd.read_parquet(os.path.join(OUT, "seaad_cells.parquet"))
rng = np.random.default_rng(41)
DONORS = ["H20.33.001", "H20.33.004", "H21.33.023", "H21.33.025", "H20.33.040"]
QS = [0.2, 0.35, 0.5, 0.65, 0.8]
rows = []
for donor in DONORS:
    d = cells[cells.donor == donor]
    for n_t in [3000, 6000, 12000]:
        sub = d.iloc[rng.choice(len(d), n_t, replace=False)]
        xy = sub[["x", "y"]].to_numpy(float); n = len(xy)
        P = xy - xy.mean(0); _, V = np.linalg.eigh(np.cov(P.T)); proj = P @ V[:, -1]
        _, nb = cKDTree(xy).query(xy, k=7)
        G = nx.Graph(); G.add_nodes_from(range(n))
        G.add_weighted_edges_from(((i, int(j), 1) for i in range(n) for j in nb[i, 1:]))
        best = 1.0
        for q in QS:
            thr = np.quantile(proj, q)
            A = np.where(proj <= thr)[0]; B = np.where(proj > thr)[0]
            src, snk = n, n + 1
            for i in A: G.add_edge(src, int(i), weight=10**5)
            for i in B: G.add_edge(int(i), snk, weight=10**5)
            val, part = nx.minimum_cut(G, src, snk, capacity="weight")
            PA = [x for x in part[0] if x < n]; PB = set(x for x in part[1] if x < n)
            cut = [x for x in PA if any(y in PB for y in G.neighbors(int(x)))]
            for i in A: G.remove_edge(src, int(i))
            for i in B: G.remove_edge(int(i), snk)
            best = min(best, len(cut)/n)
        rows.append(dict(donor=donor, n=n_t, price=best))
        print(donor, n_t, round(best, 4), flush=True)

df = pd.DataFrame(rows)
df.to_csv(os.path.join(OUT, "p2_scaling.csv"), index=False)
g = df.groupby("n").price.agg(["median", "min", "max"])
print(g)
z = np.polyfit(np.log(g.index), np.log(g["median"]), 1)
print("slope", round(z[0], 3))
json.dump({"slope": float(z[0]),
           "median": {str(k): float(v) for k, v in g["median"].items()},
           "range": {str(k): [float(g["min"][k]), float(g["max"][k])] for k in g.index}},
          open(os.path.join(OUT, "p2_scaling.json"), "w"), indent=1)
