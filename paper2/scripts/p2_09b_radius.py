# -*- coding: utf-8 -*-
"""Degree-matched radius graph, for the construction-robustness table."""
import os
import numpy as np, pandas as pd, networkx as nx
from scipy.spatial import cKDTree

OUT = r"C:\Users\otuya\Doubao\chats\2026-11-30\new-chat-5\rev_work"
cells = pd.read_parquet(os.path.join(OUT, "seaad_cells.parquet"))
rng = np.random.default_rng(7)
DON = ["H20.33.001", "H20.33.004", "H20.33.040", "H21.33.023", "H21.33.025"]
QS = [0.2, 0.35, 0.5, 0.65, 0.8]

def price(G, xy, n):
    P = xy - xy.mean(0); _, V = np.linalg.eigh(np.cov(P.T)); pr = P @ V[:, -1]
    best = 1.0
    for q in QS:
        thr = np.quantile(pr, q)
        A = np.where(pr <= thr)[0]; B = np.where(pr > thr)[0]
        s, t = n, n + 1
        for i in A: G.add_edge(s, int(i), weight=10**5)
        for i in B: G.add_edge(int(i), t, weight=10**5)
        _, part = nx.minimum_cut(G, s, t, capacity="weight")
        PA = [x for x in part[0] if x < n]; PB = set(x for x in part[1] if x < n)
        cut = [x for x in PA if any(y in PB for y in G.neighbors(int(x)))]
        for i in A: G.remove_edge(s, int(i))
        for i in B: G.remove_edge(int(i), t)
        best = min(best, len(cut) / n)
    return best

rows = []
for donor in DON:
    d = cells[cells.donor == donor]
    sub = d.iloc[rng.choice(len(d), 6000, replace=False)]
    xy = sub[["x", "y"]].to_numpy(float); n = len(xy)
    t = cKDTree(xy)
    nn = np.median(t.query(xy, k=2)[0][:, 1])
    lo, hi = 1.0 * nn, 8.0 * nn
    for _ in range(18):
        mid = 0.5 * (lo + hi)
        deg = 2 * len(t.query_pairs(mid, output_type="ndarray")) / n
        if deg < 6.0: lo = mid
        else: hi = mid
    r = 0.5 * (lo + hi)
    pairs = t.query_pairs(r, output_type="ndarray")
    G = nx.Graph(); G.add_nodes_from(range(n))
    G.add_weighted_edges_from([(int(a), int(b), 1) for a, b in pairs])
    p = price(G, xy, n)
    rows.append(dict(donor=donor, radius_um=float(r), nn_um=float(nn), degree=2 * len(pairs) / n, price=p))
    print(donor, round(r, 1), round(2 * len(pairs) / n, 2), round(p, 4), flush=True)

df = pd.DataFrame(rows)
df.to_csv(os.path.join(OUT, "p2_radius_matched.csv"), index=False)
print(df.describe()[["radius_um", "degree", "price"]].round(3))
print("median price", round(df.price.median(), 4))
