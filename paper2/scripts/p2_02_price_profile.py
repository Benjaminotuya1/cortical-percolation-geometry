"""Paper 2 - stage 1 (corrected estimand): price of a severance, as a function of where you cut.
For each donor the section is bisected at five positions along its principal axis; at each
position the minimum cut between the two halves is computed and expressed as a fraction of
cells. Equal-mass random and compact controls are run at the cheapest position.
Outputs: p2_price_profile.csv, p2_price_stats.json
"""
import os, json, time
import numpy as np, pandas as pd, networkx as nx
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

OUT = r"C:\Users\otuya\Doubao\chats\2026-11-30\new-chat-5\rev_work"
cells = pd.read_parquet(os.path.join(OUT, "seaad_cells.parquet"))
rng = np.random.default_rng(21)
N, K = 6000, 6
QS = [0.20, 0.35, 0.50, 0.65, 0.80]

def components(edges, mask, n_kept):
    m = mask[edges[0]] & mask[edges[1]]
    e = edges[:, m]
    if e.shape[1] == 0: return 1.0, 0.0
    nodes, inv = np.unique(e.ravel(), return_inverse=True)
    h = e.shape[1]
    adj = coo_matrix((np.ones(h), (inv[:h], inv[h:])), shape=(len(nodes), len(nodes)))
    _, lab = connected_components(adj, directed=False)
    s = np.sort(np.bincount(lab))[::-1] / n_kept
    return float(s[0]), float(s[1]) if len(s) > 1 else 0.0

def severance(xy, proj, q, edges, G, n):
    thr = np.quantile(proj, q)
    A = np.where(proj <= thr)[0]; B = np.where(proj > thr)[0]
    if len(A) < 50 or len(B) < 50: return None
    src, snk = n, n + 1
    for i in A: G.add_edge(src, int(i), weight=10**5)
    for i in B: G.add_edge(int(i), snk, weight=10**5)
    val, part = nx.minimum_cut(G, src, snk, capacity="weight")
    PA = np.array([x for x in part[0] if x < n], dtype=int)
    PBset = set(x for x in part[1] if x < n)
    cut = np.array([x for x in PA if any(y in PBset for y in G.neighbors(int(x)))], dtype=int)
    for i in A: G.remove_edge(src, int(i))
    for i in B: G.remove_edge(int(i), snk)
    return dict(edges=int(val), cut=cut, PA=len(PA), PB=len(part[1]) - 1)

rows = []
t0 = time.time()
for donor, d in cells.groupby("donor", observed=True):
    if len(d) < N: continue
    sub = d.iloc[rng.choice(len(d), N, replace=False)]
    xy = sub[["x", "y"]].to_numpy(float); n = len(xy)
    _, nb = cKDTree(xy).query(xy, k=K+1)
    edges = np.vstack([np.repeat(np.arange(n), K), nb[:, 1:].ravel()])
    G = nx.Graph(); G.add_nodes_from(range(n))
    G.add_weighted_edges_from(((i, int(j), 1) for i in range(n) for j in nb[i, 1:]))
    P = xy - xy.mean(0)
    _, vecs = np.linalg.eigh(np.cov(P.T))
    proj = P @ vecs[:, -1]
    best = None
    for q in QS:
        r = severance(xy, proj, q, edges, G, n)
        if r is None: continue
        m = len(r["cut"]); mass = m/n
        keep = np.ones(n, bool); keep[r["cut"]] = False
        gc, second = components(edges, keep, n - m)
        rec = dict(donor=donor, n=n, q=q, cut_edges=r["edges"], cut_cells=m, mass=mass,
                   giant_after=gc, second_after=second,
                   balance=max(r["PA"], r["PB"])/n)
        # geometry of this separator
        c = xy[r["cut"]] - xy[r["cut"]].mean(0)
        ev = np.sort(np.linalg.eigvalsh(np.cov(c.T) if m > 2 else np.eye(2)))[::-1]
        rec["elong"] = float(np.sqrt(ev[0]/max(ev[1], 1e-9)))
        rec["resid_um"] = float(2*np.sqrt(ev[1]))
        rec["cut"] = r["cut"]
        rows.append({k: v for k, v in rec.items() if k != "cut"})
        if best is None or mass < best["mass"]: best = rec
    # equal-mass controls at the cheapest position
    m = best["cut_cells"]
    rg = [components(edges, np.ones(n, bool) & ~np.isin(np.arange(n), rng.choice(n, m, replace=False)), n-m)[0] for _ in range(10)]
    cx, cy = xy[:, 0].mean(), xy[:, 1].mean()
    area = np.ptp(xy[:, 0])*np.ptp(xy[:, 1]); rr = np.sqrt(m*area/n/np.pi)
    k3 = np.ones(n, bool); k3[np.argsort(np.hypot(xy[:, 0]-cx, xy[:, 1]-cy))[:m]] = False
    g_disc, _ = components(edges, k3, n-m)
    best.update(giant_random=float(np.median(rg)), giant_disc=g_disc,
                nn_ratio=float(cKDTree(xy).query(xy[best["cut"]], k=2)[0][:, 1].mean() /
                               cKDTree(xy).query(xy, k=2)[0][:, 1].mean()))
    rows.append(dict(donor=donor, n=n, q=-1, cut_edges=best["cut_edges"], cut_cells=m, mass=best["mass"],
                     giant_after=best["giant_after"], second_after=best["second_after"],
                     balance=best["balance"], elong=best["elong"], resid_um=best["resid_um"],
                     giant_random=float(np.median(rg)), giant_disc=g_disc, nn_ratio=best["nn_ratio"]))
    print(f"{donor} best q={best['q']} mass={best['mass']:.4f} G={best['giant_after']:.3f} "
          f"rand={np.median(rg):.4f} disc={g_disc:.3f}  {time.time()-t0:.0f}s", flush=True)

df = pd.DataFrame(rows)
df.to_csv(os.path.join(OUT, "p2_price_profile.csv"), index=False)
b = df[df.q == -1]
prof = df[df.q > 0]
st = dict(n_donors=int(len(b)), price_median=float(b.mass.median()),
          price_iqr=[float(b.mass.quantile(.25)), float(b.mass.quantile(.75))],
          price_range=[float(b.mass.min()), float(b.mass.max())],
          cells_median=float(b.cut_cells.median()), edges_median=float(b.cut_edges.median()),
          giant_median=float(b.giant_after.median()), second_median=float(b.second_after.median()),
          giant_random=float(b.giant_random.median()), giant_disc=float(b.giant_disc.median()),
          elong_median=float(b.elong.median()), resid_median=float(b.resid_um.median()),
          nn_ratio=float(b.nn_ratio.median()),
          best_q_counts={str(k): int(v) for k, v in b.q.value_counts().items()} if "q" in b else {},
          profile_median={str(q): float(prof[prof.q == q].mass.median()) for q in QS},
          quartile_spread={str(q): [float(prof[prof.q == q].mass.quantile(.25)),
                                    float(prof[prof.q == q].mass.quantile(.75))] for q in QS})
with open(os.path.join(OUT, "p2_price_stats.json"), "w") as fh:
    json.dump(st, fh, indent=1)
print(json.dumps(st, indent=1))
