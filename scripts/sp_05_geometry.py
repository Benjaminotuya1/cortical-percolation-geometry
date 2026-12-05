"""Stage 4: geometry of cell loss -> when CAN a tissue graph collapse?
Three loss geometries on the same donor graph:
  compact hole (plaque-like) / scattered random / linear barrier (lesion across a tract)
Then the same statistic on real tissue.
"""
import numpy as np, pandas as pd, os
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

OUT = r"C:\Users\otuya\Doubao\chats\2026-11-30\new-chat-5\rev_work"
df = pd.read_parquet(os.path.join(OUT, "seaad_cells.parquet"))
STEPS = np.arange(0.0, 0.98, 0.02)
rng = np.random.default_rng(11)

def giant(edges, mask, n_kept):
    m = mask[edges[0]] & mask[edges[1]]
    e = edges[:, m]
    if e.shape[1] == 0: return 1.0 / max(n_kept, 1)
    nodes, inv = np.unique(e.ravel(), return_inverse=True)
    h = e.shape[1]
    adj = coo_matrix((np.ones(h), (inv[:h], inv[h:])), shape=(len(nodes), len(nodes)))
    _, lab = connected_components(adj, directed=False)
    return np.bincount(lab).max() / n_kept

def curve(edges, order, n):
    L = np.empty(len(STEPS))
    for s, f in enumerate(STEPS):
        rm = int(round(f * n)); mask = np.ones(n, bool)
        if rm: mask[order[:rm]] = False
        L[s] = giant(edges, mask, n - rm)
    return L

def f_c(L):
    for s in range(1, len(L)):
        if L[s] < 0.5 <= L[s-1]:
            return float(STEPS[s-1] + (0.5 - L[s-1])*(STEPS[s]-STEPS[s-1])/(L[s]-L[s-1]))
    return np.nan

def build(xy, k=6):
    n = len(xy); _, nb = cKDTree(xy).query(xy, k=k+1)
    return np.vstack([np.repeat(np.arange(n), k), nb[:, 1:].ravel()])

donor = "H21.33.023"
t = df[df.donor == donor].sample(n=20000, random_state=1)
xy = t[["x","y"]].to_numpy(float); n = len(t)
e = build(xy, 6)
span_x = xy[:,0].max()-xy[:,0].min(); span_y = xy[:,1].max()-xy[:,1].min()
print(f"donor {donor}  n={n}  span {span_x:.0f} x {span_y:.0f} um")
fc_rand = np.median([f_c(curve(e, rng.permutation(n), n)) for _ in range(5)])
print(f"scattered random removal      f_c = {fc_rand:.3f}\n")

print("--- A. compact holes (plaque-like), increasing covered area ---")
cx, cy = np.median(xy[:,0]), np.median(xy[:,1])
for rad in [0, 100, 200, 300, 400, 500, 700, 900]:
    if rad == 0:
        fc = fc_rand
    else:
        centres = cx + (rng.random((12,2))-0.5)*np.array([span_x, span_y])*0.6
        dmin = cKDTree(centres).query(xy)[0]
        order = np.argsort(dmin, kind="stable")
        fc = f_c(curve(e, order, n))
    cov = 12*np.pi*rad**2/(span_x*span_y)
    print(f"  radius {rad:4d} um (~{100*cov:5.1f}% area) -> f_c = {fc:.3f}")

print("\n--- B. linear barrier (lesion crossing the section), increasing width ---")
mid = np.median(xy[:,0])
for w in [0, 50, 100, 200, 300, 500, 800]:
    order = np.argsort(np.abs(xy[:,0]-mid), kind="stable") if w else rng.permutation(n)
    fc = f_c(curve(e, order, n))
    print(f"  strip half-width {w:4d} um -> f_c = {fc:.3f}")

print("\n--- C. barrier at multiple orientations (is it direction-dependent?) ---")
for ang in [0, 30, 45, 60, 90]:
    th = np.deg2rad(ang)
    proj = xy[:,0]*np.cos(th) + xy[:,1]*np.sin(th)
    order = np.argsort(np.abs(proj-np.median(proj)), kind="stable")
    print(f"  angle {ang:3d} deg, width 200um -> f_c = {f_c(curve(e, order, n)):.3f}")

print("\n--- D. two orthogonal barriers (fragmentation into quadrants) ---")
def two_barrier(w=200):
    d1 = np.abs(xy[:,0]-np.median(xy[:,0])); d2 = np.abs(xy[:,1]-np.median(xy[:,1]))
    return np.argsort(np.minimum(d1,d2), kind="stable")
print(f"  two crossed barriers w=200um -> f_c = {f_c(curve(e, two_barrier(), n)):.3f}")

print("\n--- E. what fraction of a barrier is needed for immediate collapse? ---")
for frac in [0.05, 0.1, 0.15, 0.2, 0.3]:
    k_remove = int(frac*n)
    mask = np.ones(n, bool)
    order = np.argsort(np.abs(xy[:,0]-mid), kind="stable")
    mask[order[:k_remove]] = False
    print(f"  remove {100*frac:4.0f}% as a strip -> largest component = {giant(e, mask, n-k_remove):.3f}")
