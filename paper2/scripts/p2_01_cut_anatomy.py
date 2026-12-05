"""Paper 2 - stage 1: anatomy of the cheapest cut, and the equal-mass control.
For each donor, at a fixed patch size:
  - global minimum cut between opposing margins
  - the separator (cut cells) and what removing it does to the graph
  - the SAME number of cells removed at random, and in a compact disc, as controls
  - geometry of the separator: elongation, residual width, orientation, local density
Outputs: p2_cut_anatomy.csv, p2_cut_stats.json
"""
import os, json, time
import numpy as np, pandas as pd, networkx as nx
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

OUT = r"C:\Users\otuya\Doubao\chats\2026-11-30\new-chat-5\rev_work"
cells = pd.read_parquet(os.path.join(OUT, "seaad_cells.parquet"))
rng = np.random.default_rng(21)
N = 6000

def build(xy, k=6):
    n = len(xy); _, nb = cKDTree(xy).query(xy, k=k+1)
    return np.vstack([np.repeat(np.arange(n), k), nb[:, 1:].ravel()])

def components(edges, mask, n_kept):
    m = mask[edges[0]] & mask[edges[1]]
    e = edges[:, m]
    if e.shape[1] == 0:
        return np.array([1]), 1.0
    nodes, inv = np.unique(e.ravel(), return_inverse=True)
    h = e.shape[1]
    adj = coo_matrix((np.ones(h), (inv[:h], inv[h:])), shape=(len(nodes), len(nodes)))
    _, lab = connected_components(adj, directed=False)
    sizes = np.sort(np.bincount(lab))[::-1] / n_kept
    return sizes, float(sizes[0])

rows = []
t0 = time.time()
for donor, d in cells.groupby("donor", observed=True):
    if len(d) < N: continue
    idx = rng.choice(len(d), N, replace=False)
    sub = d.iloc[idx]
    xy = sub[["x", "y"]].to_numpy(float); n = len(xy)
    e = build(xy, 6)
    G = nx.Graph(); G.add_nodes_from(range(n))
    G.add_weighted_edges_from(((i, int(j), 1) for i in range(n) for j in e[1][i*6:(i+1)*6]))
    lo, hi = np.percentile(xy[:, 0], [5, 95])
    src, snk = n, n + 1
    for i in np.where(xy[:, 0] <= lo)[0]: G.add_edge(src, int(i), weight=10**5)
    for i in np.where(xy[:, 0] >= hi)[0]: G.add_edge(int(i), snk, weight=10**5)
    val, part = nx.minimum_cut(G, src, snk, capacity="weight")
    A = np.array([x for x in part[0] if x < n]); B = np.array([x for x in part[1] if x < n])
    Bset = set(B.tolist())
    cut_idx = np.array([x for x in A if any(y in Bset for y in G.neighbors(int(x)))], dtype=int)
    m = len(cut_idx); mass = m / n

    keep = np.ones(n, bool); keep[cut_idx] = False
    sizes_cut, giant_cut = components(e, keep, n - m)

    # controls at identical mass
    rand_giant = []
    for _ in range(10):
        k2 = np.ones(n, bool); k2[rng.choice(n, m, replace=False)] = False
        rand_giant.append(components(e, k2, n - m)[1])
    # compact disc of equal area
    cx, cy = xy[:, 0].mean(), xy[:, 1].mean()
    area = (xy[:, 0].max()-xy[:, 0].min()) * (xy[:, 1].max()-xy[:, 1].min())
    rr = np.sqrt(m * area / n / np.pi)
    dd = np.hypot(xy[:, 0]-cx, xy[:, 1]-cy)
    k3 = np.ones(n, bool); k3[np.argsort(dd)[:m]] = False
    giant_disc = components(e, k3, n - m)[1]

    # geometry of the separator
    P = xy[cut_idx] - xy[cut_idx].mean(0)
    cov = np.cov(P.T) if m > 2 else np.eye(2)
    ev = np.sort(np.linalg.eigvalsh(cov))[::-1]
    elong = float(np.sqrt(ev[0] / max(ev[1], 1e-9)))
    resid = float(2 * np.sqrt(ev[1]))
    ang = float(np.degrees(np.arctan2(*np.linalg.eigh(cov)[1][:, -1][::-1])))
    nn_all = cKDTree(xy).query(xy, k=2)[0][:, 1].mean()
    nn_cut = cKDTree(xy).query(xy[cut_idx], k=2)[0][:, 1].mean()

    rows.append(dict(donor=donor, n=n, cut_edges=int(val), cut_cells=m, mass=mass,
                     giant_after_cut=giant_cut, second_after_cut=float(sizes_cut[1]) if len(sizes_cut) > 1 else 0.0,
                     giant_random=float(np.median(rand_giant)), giant_disc=giant_disc,
                     elong=elong, resid_um=resid, angle_deg=ang,
                     nn_cut_um=float(nn_cut), nn_all_um=float(nn_all)))
    print(f"{donor} m={m} mass={mass:.4f} G_cut={giant_cut:.3f} G_rand={np.median(rand_giant):.4f} "
          f"G_disc={giant_disc:.3f} elong={elong:.1f} resid={resid:.0f}um  {time.time()-t0:.0f}s", flush=True)

df = pd.DataFrame(rows)
df.to_csv(os.path.join(OUT, "p2_cut_anatomy.csv"), index=False)
st = dict(n_donors=int(len(df)),
          mass_median=float(df.mass.median()), mass_iqr=[float(df.mass.quantile(.25)), float(df.mass.quantile(.75))],
          mass_range=[float(df.mass.min()), float(df.mass.max())],
          cells_median=float(df.cut_cells.median()), edges_median=float(df.cut_edges.median()),
          giant_cut_median=float(df.giant_after_cut.median()),
          giant_random_median=float(df.giant_random.median()),
          giant_disc_median=float(df.giant_disc.median()),
          second_median=float(df.second_after_cut.median()),
          elong_median=float(df.elong.median()), resid_median=float(df.resid_um.median()),
          nn_ratio=float((df.nn_cut_um/df.nn_all_um).median()),
          frac_disconnected=float((df.giant_after_cut < 0.6).mean()))
with open(os.path.join(OUT, "p2_cut_stats.json"), "w") as fh:
    json.dump(st, fh, indent=1)
print(json.dumps(st, indent=1))
