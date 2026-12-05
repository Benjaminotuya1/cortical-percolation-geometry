"""Paper 2 - exact minimum cut at full section resolution (no subsampling).
Answers the reviewer point that every section was randomly thinned to n = 6,000, and
that a modern max-flow can solve the un-thinned graph outright.
Estimand is the same as p2_02: the cheapest of five bisections along the principal
axis, expressed as the fraction of cells in the cut set.
Outputs: p2_fullres.csv
"""
import os, json, time
import numpy as np, pandas as pd
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import maximum_flow, breadth_first_order

OUT = r"C:\Users\otuya\Doubao\chats\2026-11-30\new-chat-5\rev_work"
cells = pd.read_parquet(os.path.join(OUT, "seaad_cells.parquet"))
rng = np.random.default_rng(21)
K = 6
QS = [0.20, 0.35, 0.50, 0.65, 0.80]
BIG = 10 ** 7


def knn_edges(xy, k=K):
    _, nb = cKDTree(xy).query(xy, k=k + 1)
    i = np.repeat(np.arange(len(xy)), k)
    j = nb[:, 1:].ravel()
    return i, j


def one_cut(i, j, n, A, B):
    src, snk = n, n + 1
    ri = np.concatenate([i, j, np.full(len(A), src), B])
    ci = np.concatenate([j, i, A, np.full(len(B), snk)])
    cap = np.concatenate([np.ones(len(i) * 2, dtype=np.int32),
                          np.full(len(A) + len(B), BIG, dtype=np.int32)])
    g = coo_matrix((cap, (ri, ci)), shape=(n + 2, n + 2)).tocsr()
    res = maximum_flow(g, src, snk)
    residual = (g - res.flow).tocsr()
    residual.data = np.maximum(residual.data, 0)
    residual.eliminate_zeros()
    order = breadth_first_order(residual, src, directed=True, return_predecessors=False)
    inA = np.zeros(n + 2, bool)
    inA[order] = True
    side = inA[:n]
    cross = side[i] & (~side[j])
    return int(np.unique(i[cross]).size), int(res.flow_value)


def profile(xy, k=K):
    n = len(xy)
    i, j = knn_edges(xy, k)
    P = xy - xy.mean(0)
    _, vecs = np.linalg.eigh(np.cov(P.T))
    proj = P @ vecs[:, -1]
    best = None
    for q in QS:
        thr = np.quantile(proj, q)
        A = np.where(proj <= thr)[0]
        B = np.where(proj > thr)[0]
        c, f = one_cut(i, j, n, A, B)
        if best is None or c < best[0]:
            best = (c, q, f)
    return dict(price=100.0 * best[0] / n, cut_cells=best[0], q=best[1], flow=best[2], n=n)


rows, t0 = [], time.time()
donors = sorted(cells.donor.unique(), key=lambda d: -len(cells[cells.donor == d]))
for donor in donors:
    d = cells[cells.donor == donor]
    full = profile(d[["x", "y"]].to_numpy(float))
    sub = d.iloc[rng.choice(len(d), 6000, replace=False)]
    small = profile(sub[["x", "y"]].to_numpy(float))
    rows.append(dict(donor=str(donor), n_full=full["n"], price_full=full["price"],
                     cut_full=full["cut_cells"], price_sub=small["price"],
                     cut_sub=small["cut_cells"], flow_full=full["flow"],
                     ratio=small["price"] / full["price"]))
    print(rows[-1], flush=True)

df = pd.DataFrame(rows)
df.to_csv(os.path.join(OUT, "p2_fullres.csv"), index=False)
print("\nfull  median %.3f IQR %.3f-%.3f range %.3f-%.3f" %
      (df.price_full.median(), df.price_full.quantile(.25),
       df.price_full.quantile(.75), df.price_full.min(), df.price_full.max()))
print("sub   median %.3f IQR %.3f-%.3f" %
      (df.price_sub.median(), df.price_sub.quantile(.25), df.price_sub.quantile(.75)))
print("ratio median %.2f    n range %d-%d (median %d)" %
      (df.ratio.median(), df.n_full.min(), df.n_full.max(), df.n_full.median()))
sl = np.polyfit(np.log(df.n_full), np.log(df.price_full), 1)[0]
print("slope of log price vs log n across donors: %.2f" % sl)
print("total %.1f s" % (time.time() - t0))
