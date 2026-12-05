"""Stage 6 (new): price the cheapest disconnection of a cortical patch.
Global min edge-cut between the left and right margins of a real donor section,
then translate the cut into a cell-mass cost. Compare with the empirical barrier run.
"""
import os, json
import numpy as np, pandas as pd
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix, csr_matrix
from scipy.sparse.csgraph import maximum_flow, connected_components

OUT = r"C:\Users\otuya\Doubao\chats\2026-11-30\new-chat-5\rev_work"
cells = pd.read_parquet(os.path.join(OUT, "seaad_cells.parquet"))
rng = np.random.default_rng(5)
res = {}

def build(xy, k=6):
    n = len(xy); _, nb = cKDTree(xy).query(xy, k=k+1)
    return np.vstack([np.repeat(np.arange(n), k), nb[:, 1:].ravel()])

for donor in ["H21.33.023", "H20.33.004", "H21.33.025"]:
    d = cells[cells.donor == donor]
    if len(d) > 12000: d = d.sample(n=12000, random_state=1)
    xy = d[["x", "y"]].to_numpy(float); n = len(xy)
    e = build(xy, 6)
    # node ids: 0..n-1 cells, n = source, n+1 = sink
    src, snk = n, n+1
    x0, x1 = np.percentile(xy[:, 0], 4), np.percentile(xy[:, 0], 96)
    left = np.where(xy[:, 0] <= x0)[0]; right = np.where(xy[:, 0] >= x1)[0]
    rows = np.concatenate([e[0], e[1], np.full(len(left), src), np.full(len(right), snk)])
    cols = np.concatenate([e[1], e[0], left, right])
    cap = np.ones(len(rows), dtype=np.int32)
    g = csr_matrix((cap, (rows, cols)), shape=(n+2, n+2))
    g.sum_duplicates()
    flow = maximum_flow(g, src, snk)
    val = flow.flow_value
    # cells incident to a saturated edge = the cut population
    F = flow.flow.tocsr()
    coo = F.tocoo()
    sat = coo.data > 0
    cu = np.unique(np.concatenate([coo.row[sat], coo.col[sat]]))
    cu = cu[cu < n]
    mass = len(cu)/n
    # verify: removing those cells separates source from sink
    keep = np.ones(n, bool); keep[cu] = False
    m = keep[e[0]] & keep[e[1]]
    ee = e[:, m]
    nodes, inv = np.unique(ee.ravel(), return_inverse=True)
    adj = coo_matrix((np.ones(ee.shape[1]), (inv[:ee.shape[1]], inv[ee.shape[1]:])),
                     shape=(len(nodes), len(nodes)))
    _, lab = connected_components(adj, directed=False)
    big = np.bincount(lab).max()/keep.sum()
    res[donor] = dict(n=n, min_cut_edges=int(val), cut_cells=int(len(cu)),
                      mass=float(mass), giant_after=float(big),
                      width_um=float(np.ptp(xy[cu, 0])) if len(cu) else None)
    print(f"{donor} n={n}  min-cut edges={val}  cells in cut={len(cu)}  mass={mass:.4f}  "
          f"giant after={big:.3f}")

with open(os.path.join(OUT, "mincut_pilot.json"), "w") as fh:
    json.dump(res, fh, indent=1)
print("wrote mincut_pilot.json")
