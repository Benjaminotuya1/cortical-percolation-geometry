# -*- coding: utf-8 -*-
"""Pseudo-3D separation test, corrected geometry (rod interior, 40-layer slab)."""
import os
import numpy as np, pandas as pd
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

OUT = r"C:\Users\otuya\Doubao\chats\2026-11-30\new-chat-5\rev_work"
cells = pd.read_parquet(os.path.join(OUT, "seaad_cells.parquet"))
rng = np.random.default_rng(11)
DON = ["H20.33.001", "H20.33.004", "H20.33.040", "H21.33.023", "H21.33.025"]

def giant(n, e, keep):
    keep = np.asarray(keep); m = int(keep.sum())
    if m == 0: return 0.0
    idx = -np.ones(n, dtype=np.int64); idx[keep] = np.arange(m)
    e2 = e[keep[e[:, 0]] & keep[e[:, 1]]]
    if len(e2) == 0: return 1.0 / m
    A = coo_matrix((np.ones(len(e2)), (idx[e2[:, 0]], idx[e2[:, 1]])), shape=(m, m))
    _, lab = connected_components(A, directed=False)
    return np.bincount(lab).max() / m

rows = []
for donor in DON:
    d = cells[cells.donor == donor]
    xy_all = d[["x", "y"]].to_numpy(float)
    H, xe, ye = np.histogram2d(xy_all[:, 0], xy_all[:, 1], bins=24)
    i, j = np.unravel_index(np.argmax(H), H.shape)
    cx = 0.5 * (xe[i] + xe[i + 1]); cy = 0.5 * (ye[j] + ye[j + 1])
    half = 600.0
    w = (np.abs(xy_all[:, 0] - cx) < half) & (np.abs(xy_all[:, 1] - cy) < half)
    xy = xy_all[w]
    if len(xy) > 5000:
        xy = xy[rng.choice(len(xy), 5000, replace=False)]
    nn = float(np.median(cKDTree(xy).query(xy, k=2)[0][:, 1]))
    NL = 40; dz = nn; Ht = (NL - 1) * dz
    pts = []
    for k in range(NL):
        p = xy + rng.normal(0, 0.25 * nn, xy.shape)
        pts.append(np.column_stack([p, np.full(len(p), k * dz)]))
    P3 = np.vstack(pts); n = len(P3)
    nb = cKDTree(P3).query(P3, k=7)[1]
    e = np.column_stack([np.repeat(np.arange(n), 6), nb[:, 1:].ravel()])
    e = e[e[:, 0] != e[:, 1]]
    # rod radius chosen so the cylinder occupies ~4.5% of the slab volume
    r_rod = np.sqrt(0.045 * (2 * half) * Ht / np.pi)
    cz = 0.5 * Ht
    def rep(name, keep):
        rows.append(dict(donor=donor, lesion=name, mass=float((~keep).sum() / n),
                         giant=float(giant(n, e, keep)), nodes=n, spacing=nn, thickness=Ht,
                         radius_or_half=r_rod if name.startswith("rod") else 40.0))
    rep("rod", ~(np.hypot(P3[:, 0] - cx, P3[:, 2] - cz) < r_rod))
    rep("sheet_x", ~(np.abs(P3[:, 0] - cx) < 40))
    rep("sheet_y", ~(np.abs(P3[:, 1] - cy) < 40))
    print(donor, len(xy), n, round(r_rod, 1), round(Ht, 0), flush=True)

t = pd.DataFrame(rows)
t.to_csv(os.path.join(OUT, "p2_threeD.csv"), index=False)
print(t.groupby("lesion")[["mass", "giant"]].agg(["median", "min", "max"]).round(3))
