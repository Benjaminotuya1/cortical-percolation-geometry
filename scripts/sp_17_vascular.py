"""Stage 5 (new): does the cortical vasculature act as a percolation cut set?
Pilot:
  A. mechanistic - remove cells within r of the endothelial point cloud (the vascular
     tree traced by its own endothelial cells) and measure f_c, versus area-matched
     random removal and a compact (plaque-like) hole of the same size.
  B. clinical - is the per-donor collapse threshold related to vascular pathology
     (CAA score, microinfarct count, arteriolosclerosis) rather than plaque/tangle stage?
Outputs: seaad_vascular_fc.csv, vascular_pilot.json
"""
import os, json
import numpy as np, pandas as pd
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.stats import spearmanr

OUT = r"C:\Users\otuya\Doubao\chats\2026-11-30\new-chat-5\rev_work"
STEPS = np.arange(0.0, 0.98, 0.01)
rng = np.random.default_rng(17)

cells = pd.read_parquet(os.path.join(OUT, "seaad_cells.parquet"))

# --- attach subclass from the h5ad (row order must match) ---
import h5py
H5 = r"C:\Users\otuya\Downloads\Papers for publication\Under consideration\Spatial Transcritomics\Reanalysis_2026\data\SEAAD_MTG_MERFISH.2024-12-11.h5ad"
def cat(f, k):
    g = f["obs"][k]
    cats = [x.decode() if isinstance(x, bytes) else x for x in g["categories"][:]]
    return np.asarray(cats, dtype=object)[g["codes"][:]]
with h5py.File(H5, "r") as f:
    sub = cat(f, "Subclass"); don = cat(f, "Donor ID")
    caa = cat(f, "Overall CAA Score")
    art = cat(f, "Arteriolosclerosis"); ath = cat(f, "Atherosclerosis")
    mib = f["obs"]["Total Microinfarcts (not observed grossly)"][:]
    thal = cat(f, "Thal")
assert len(sub) == len(cells), (len(sub), len(cells))
print("donor order matches:", bool((don == cells["donor"].to_numpy()).all()))
cells["subclass"] = sub
cells["caa"] = caa; cells["art"] = art; cells["ath"] = ath
cells["mib"] = mib; cells["thal"] = thal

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
    for s, fr in enumerate(STEPS):
        rm = int(round(fr * n)); mask = np.ones(n, bool)
        if rm: mask[order[:rm]] = False
        L[s] = giant(edges, mask, n - rm)
    return L

def f_c(L):
    for s in range(1, len(L)):
        if L[s] < 0.5 <= L[s-1]:
            return float(STEPS[s-1] + (0.5 - L[s-1])*(STEPS[s]-STEPS[s-1])/(L[s]-L[s-1]))
    return float("nan")

def build(xy, k=6):
    n = len(xy); _, nb = cKDTree(xy).query(xy, k=k+1)
    return np.vstack([np.repeat(np.arange(n), k), nb[:, 1:].ravel()])

pilot = {}
DONORS = ["H21.33.023", "H20.33.004", "H21.33.025"]
for donor in DONORS:
    d = cells[cells.donor == donor]
    if len(d) > 20000: d = d.sample(n=20000, random_state=1)
    xy = d[["x", "y"]].to_numpy(float); n = len(xy)
    e = build(xy, 6)
    nn = cKDTree(xy).query(xy, k=2)[0][:, 1]
    link = float(np.median(nn))
    fc_rand = float(np.median([f_c(curve(e, rng.permutation(n), n)) for _ in range(5)]))
    endo = d["subclass"].to_numpy() == "Endothelial"
    ne = int(endo.sum())
    de = cKDTree(xy[endo]).query(xy)[0] if ne else np.full(n, np.inf)
    span = (xy[:, 0].max()-xy[:, 0].min(), xy[:, 1].max()-xy[:, 1].min())
    area = span[0]*span[1]
    rows = []
    for mult in [2, 3, 4, 6, 8]:
        r = mult*link
        order = np.argsort(de, kind="stable")
        mass = float((de < r).mean())
        if mass >= 0.9: continue
        fc_v = f_c(curve(e, order, n))
        # same mass, scattered at random
        k_rm = int(round(mass*n))
        o2 = rng.permutation(n)
        m2 = np.ones(n, bool); m2[o2[:k_rm]] = False
        g_rand = giant(e, m2, n-k_rm)
        # same mass, one compact disc (plaque-like)
        cx, cy = np.median(xy[:, 0]), np.median(xy[:, 1])
        rr = np.sqrt(mass*area/np.pi)
        dd = np.hypot(xy[:, 0]-cx, xy[:, 1]-cy)
        o3 = np.argsort(dd, kind="stable")
        fc_disc = f_c(curve(e, o3, n))
        rows.append(dict(donor=donor, r_um=r, mult=mult, mass=mass,
                         fc_vascular=fc_v, giant_at_mass_vasc=float(giant(e, np.ones(n, bool) & (de >= r), int((de >= r).sum()))),
                         giant_at_mass_random=g_rand, fc_compact_disc=fc_disc))
        print(f"{donor} r={r:6.1f}um mult={mult} mass={mass:5.3f}  fc_vasc={fc_v:.3f}  "
              f"G_vasc={rows[-1]['giant_at_mass_vasc']:.3f} G_rand={g_rand:.3f}  fc_disc={fc_disc:.3f}")
    pilot[donor] = dict(n=n, n_endothelial=ne, link_um=link, fc_random=fc_rand,
                        fc_vascular=rows, caa=str(d["caa"].iloc[0]), art=str(d["art"].iloc[0]),
                        mib=float(d["mib"].iloc[0]), thal=str(d["thal"].iloc[0]))
    print(f"  -> {donor}: fc_random={fc_rand:.3f}  endo={ne}/{n}  CAA={d['caa'].iloc[0]} art={d['art'].iloc[0]} mib={d['mib'].iloc[0]}")

# --- B. per-donor pathology vs collapse threshold ---
geo = pd.read_csv(os.path.join(OUT, "seaad_geometry_all.csv"))
print("\ngeo columns:", list(geo.columns))
fc_col = [c for c in geo.columns if c.startswith("fc")]
print("fc columns:", fc_col)
path = cells.groupby("donor", observed=True).agg(caa=("caa", "first"), art=("art", "first"),
                                                 ath=("ath", "first"), mib=("mib", "first"),
                                                 thal=("thal", "first")).reset_index()
ORD = {"Not identified": 0, "Mild": 1, "Moderate": 2, "Severe": 3, "None": 0}
path["caa_o"] = path.caa.map({"Not identified": 0, "Mild": 1, "Moderate": 2, "Severe": 3})
path["art_o"] = path.art.map(ORD); path["ath_o"] = path.ath.map(ORD)
path["thal_o"] = path.thal.str.extract(r"(\d+)").astype(float)
m = geo.merge(path, on="donor", how="left")
res = {}
for c in fc_col:
    for v in ["caa_o", "art_o", "ath_o", "mib", "thal_o"]:
        mm = m[[c, v]].dropna()
        if mm[v].nunique() < 3: continue
        rho, p = spearmanr(mm[c], mm[v])
        res[f"{c}~{v}"] = dict(rho=float(rho), p=float(p), n=int(len(mm)))
        print(f"{c:10s} ~ {v:7s} rho={rho:+.3f} p={p:.4f} n={len(mm)}")

m.to_csv(os.path.join(OUT, "seaad_vascular_fc.csv"), index=False)
with open(os.path.join(OUT, "vascular_pilot.json"), "w") as fh:
    json.dump(dict(pilot=pilot, correlations=res), fh, indent=1, default=str)
print("\nwrote seaad_vascular_fc.csv, vascular_pilot.json")
