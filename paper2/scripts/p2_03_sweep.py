"""Paper 2 - stage 2: geometry sweep at matched mass on real tissue.
For five donors, four lesion geometries are laid over the same graph and the surviving
largest component is measured against the mass removed:
  full-length line (through-going), half-length line, compact disc, random.
Outputs: p2_sweep.csv
"""
import os, itertools
import numpy as np, pandas as pd
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

OUT = r"C:\Users\otuya\Doubao\chats\2026-11-30\new-chat-5\rev_work"
cells = pd.read_parquet(os.path.join(OUT, "seaad_cells.parquet"))
rng = np.random.default_rng(7)
DONORS = ["H20.33.001", "H20.33.004", "H21.33.023", "H21.33.025", "H20.33.040"]
WIDTHS = [20, 40, 70, 100, 200, 400, 800]

def build(xy, k=6):
    n = len(xy); _, nb = cKDTree(xy).query(xy, k=k+1)
    return np.vstack([np.repeat(np.arange(n), k), nb[:, 1:].ravel()])

def giant(edges, keep, nk):
    m = keep[edges[0]] & keep[edges[1]]
    e = edges[:, m]
    if e.shape[1] == 0: return 1.0
    nodes, inv = np.unique(e.ravel(), return_inverse=True)
    h = e.shape[1]
    adj = coo_matrix((np.ones(h), (inv[:h], inv[h:])), shape=(len(nodes), len(nodes)))
    _, lab = connected_components(adj, directed=False)
    return float(np.bincount(lab).max()/nk)

rows = []
for donor in DONORS:
    d = cells[cells.donor == donor].sample(n=20000, random_state=1)
    xy = d[["x", "y"]].to_numpy(float); n = len(xy)
    e = build(xy, 6)
    P = xy - xy.mean(0)
    _, vecs = np.linalg.eigh(np.cov(P.T))
    axis = vecs[:, -1]; perp = vecs[:, 0]
    proj_axis = P @ axis; proj_perp = P @ perp
    L = np.ptp(proj_axis)
    for w in WIDTHS:
        for geom in ["line", "half", "disc"]:
            if geom == "line":
                sel = np.abs(proj_perp - np.median(proj_perp)) <= w/2
            elif geom == "half":
                sel = (np.abs(proj_perp - np.median(proj_perp)) <= w/2) & (proj_axis >= 0)
            else:
                area = L * np.ptp(proj_perp)
                rr = np.sqrt((w*L/2)/np.pi)  # disc with the area of a w x L/2 strip
                sel = np.hypot(proj_axis, proj_perp) <= rr
            m = int(sel.sum())
            if m == 0 or m > 0.95*n: continue
            keep = ~sel
            g = giant(e, keep, n - m)
            rows.append(dict(donor=donor, n=n, geom=geom, width_um=w, mass=m/n,
                             giant=g, disconnected=(g < 0.75)))
        # random at the mass of the full line
        sel = np.abs(proj_perp - np.median(proj_perp)) <= w/2
        m = int(sel.sum())
        if 0 < m < 0.95*n:
            g = float(np.median([giant(e, ~np.isin(np.arange(n), rng.choice(n, m, replace=False)), n-m)
                                 for _ in range(5)]))
            rows.append(dict(donor=donor, n=n, geom="random", width_um=w, mass=m/n,
                             giant=g, disconnected=(g < 0.75)))
    print(donor, "done", flush=True)

df = pd.DataFrame(rows)
df.to_csv(os.path.join(OUT, "p2_sweep.csv"), index=False)
print(df.groupby("geom")[["mass", "giant"]].median())
print("\nwidth independence for full lines:")
print(df[df.geom == "line"].groupby("width_um")[["mass", "giant"]].median())
