# -*- coding: utf-8 -*-
"""Paper 2 - extension: (a) disc sweep to the random threshold,
(b) alternative graph constructions, (c) pseudo-3D separation test."""
import os, json
import numpy as np, pandas as pd, networkx as nx
from scipy.spatial import cKDTree, Delaunay
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

OUT = r"C:\Users\otuya\Doubao\chats\2026-11-30\new-chat-5\rev_work"
cells = pd.read_parquet(os.path.join(OUT, "seaad_cells.parquet"))
rng = np.random.default_rng(7)
DON = ["H20.33.001", "H20.33.004", "H20.33.040", "H21.33.023", "H21.33.025"]
QS = [0.2, 0.35, 0.5, 0.65, 0.8]
res = {}

# ---------------------------------------------------------------- (a) disc sweep
def giant_frac(n, edges, keep):
    keep = np.asarray(keep)
    m = keep.sum()
    if m == 0:
        return 0.0
    idx = -np.ones(n, dtype=int); idx[keep] = np.arange(m)
    e = edges[keep[edges[:, 0]] & keep[edges[:, 1]]]
    if len(e) == 0:
        return 1.0 / m
    A = coo_matrix((np.ones(len(e)), (idx[e[:, 0]], idx[e[:, 1]])), shape=(m, m))
    _, lab = connected_components(A, directed=False)
    return np.bincount(lab).max() / m

rows = []
for donor in DON:
    d = cells[cells.donor == donor]
    sub = d.iloc[rng.choice(len(d), 20000, replace=False)]
    xy = sub[["x", "y"]].to_numpy(float)
    _, nb = cKDTree(xy).query(xy, k=7)
    e = np.array([(i, j) for i in range(len(xy)) for j in nb[i, 1:]])
    c = xy.mean(0)
    r = np.hypot(*(xy - c).T)
    order = np.argsort(r)
    for pct in [1, 5, 10, 15, 20, 25, 30, 35, 40, 43, 46]:
        k = int(round(len(xy) * pct / 100))
        keep = np.ones(len(xy), bool); keep[order[:k]] = False
        rows.append(dict(donor=donor, mass=pct, giant=giant_frac(len(xy), e, keep)))
disc = pd.DataFrame(rows)
disc.to_csv(os.path.join(OUT, "p2_disc_sweep.csv"), index=False)
g = disc.groupby("mass").giant.median()
print("disc sweep:"); print(g.round(3))

# ---------------------------------------------------------------- (b) constructions
def price_graph(G, xy, n):
    P = xy - xy.mean(0); _, V = np.linalg.eigh(np.cov(P.T)); proj = P @ V[:, -1]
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
        best = min(best, len(cut) / n)
    return best

rows = []
for donor in DON:
    d = cells[cells.donor == donor]
    sub = d.iloc[rng.choice(len(d), 6000, replace=False)]
    xy = sub[["x", "y"]].to_numpy(float); n = len(xy)
    dd, _ = cKDTree(xy).query(xy, k=2)
    nn = np.median(dd[:, 1])
    # Delaunay
    tri = Delaunay(xy)
    G = nx.Graph(); G.add_nodes_from(range(n))
    for s in tri.simplices:
        for a in range(3):
            for b in range(a + 1, 3):
                G.add_weighted_edges_from([(int(s[a]), int(s[b]), 1)])
    ddeg = 2 * G.number_of_edges() / n
    pdel = price_graph(G, xy, n)
    # radius graph, degree matched to k = 6
    rad = 2.2 * nn
    G = nx.Graph(); G.add_nodes_from(range(n)); G.add_weighted_edges_from([])
    pairs = cKDTree(xy).query_pairs(rad, output_type="ndarray")
    G.add_weighted_edges_from([(int(a), int(b), 1) for a, b in pairs])
    prad = price_graph(G, xy, n)
    rows.append(dict(donor=donor, nn_um=nn, radius_um=rad, price_delaunay=pdel, price_radius=prad,
                     degree_radius=2 * len(pairs) / n, degree_delaunay=ddeg))
    print(donor, round(pdel, 4), round(prad, 4), "deg~", round(2 * len(pairs) / n, 2), flush=True)
con = pd.DataFrame(rows)
con.to_csv(os.path.join(OUT, "p2_constructions.csv"), index=False)
print(con[["price_delaunay", "price_radius"]].median())

# ---------------------------------------------------------------- (c) pseudo-3D
res["threeD"] = []
for donor in DON:
    d = cells[cells.donor == donor]
    xy_all = d[["x", "y"]].to_numpy(float)
    # densest 2 x 2 mm window
    H, xe, ye = np.histogram2d(xy_all[:, 0], xy_all[:, 1], bins=20)
    i, j = np.unravel_index(np.argmax(H), H.shape)
    x0 = 0.5 * (xe[i] + xe[i + 1]); y0 = 0.5 * (ye[j] + ye[j + 1])
    w = (np.abs(xy_all[:, 0] - x0) < 1000) & (np.abs(xy_all[:, 1] - y0) < 1000)
    xy = xy_all[w]
    nn = np.median(cKDTree(xy).query(xy, k=2)[0][:, 1])
    dz = nn
    NL = 24
    pts = []
    for k in range(NL):
        p = xy + rng.normal(0, 0.25 * nn, xy.shape)
        pts.append(np.column_stack([p, np.full(len(p), k * dz)]))
    P3 = np.vstack(pts)
    n = len(P3)
    _, nb = cKDTree(P3).query(P3, k=7)
    e = np.array([(a, b) for a in range(n) for b in nb[a, 1:]])
    Ht = (NL - 1) * dz
    cx = x0; cy = y0; cz = 0.5 * Ht

    def report(name, keep):
        m = (~keep).sum() / n
        res["threeD"].append(dict(donor=donor, lesion=name, mass=float(m),
                                  giant=float(giant_frac(n, e, keep)), n=n,
                                  spacing=float(nn), thickness=float(Ht)))

    # rod: full depth in y, radius 100 um about a vertical (y) axis at (cx, cz)
    keep = ~(np.hypot(P3[:, 0] - cx, P3[:, 2] - cz) < 100)
    report("rod_d100", keep)
    # sheet perpendicular to x (stands like a wall across the section)
    keep = ~(np.abs(P3[:, 0] - cx) < 40)
    report("sheet_x", keep)
    # sheet perpendicular to y (laminar band, parallel to the pial surface)
    keep = ~(np.abs(P3[:, 1] - cy) < 40)
    report("sheet_y", keep)
    print(donor, "slice cells", len(xy), "3D nodes", n, flush=True)

t3 = pd.DataFrame(res["threeD"])
t3.to_csv(os.path.join(OUT, "p2_threeD.csv"), index=False)
print(t3.groupby("lesion")[["mass", "giant"]].median().round(3))
