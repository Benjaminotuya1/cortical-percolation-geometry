"""Stage 2a: per-cell module scores from SEA-AD MTG MERFISH.
Chunked read of the dense X matrix; keeps only what stage 2b needs.
"""
import h5py, numpy as np, pandas as pd, os

PATH = r"C:\Users\otuya\Downloads\Papers for publication\Under consideration\Spatial Transcritomics\Reanalysis_2026\data\SEAAD_MTG_MERFISH.2024-12-11.h5ad"
OUT  = r"C:\Users\otuya\Doubao\chats\2026-11-30\new-chat-5\rev_work"

SYNAPSE = ["NLGN1","NRG1","CLSTN2","SORCS1","KIRREL3","GRIN2A","GRIN3A","NTNG2",
           "ROBO1","ROBO2","DCC","SLIT3","SEMA6D","GPC5","CDH6","GRM7","GRM8","GRIK3"]
ACTIV   = ["CD74","CTSS","LRP1B","ITGB8","LAMA4","SULF1","COL11A1","EGFR","NFIA","MOG","DCN"]

f = h5py.File(PATH, "r")
genes = np.array([g.decode() if isinstance(g, bytes) else str(g) for g in f["var"]["_index"][:]])
print("panel size", len(genes))

def idx(names):
    hit = [n for n in names if n in genes]
    miss = [n for n in names if n not in genes]
    if miss: print("  absent from panel:", miss)
    return np.array([int(np.where(genes == n)[0][0]) for n in hit]), hit

sy_i, sy_hit = idx(SYNAPSE)
ac_i, ac_hit = idx(ACTIV)
bl_i, bl_hit = idx([g for g in genes if g.startswith("Blank-")])
print("synapse kept", len(sy_hit), "activation kept", len(ac_hit), "blank", len(bl_hit))

obs = f["obs"]
def col(k):
    g = obs[k]
    if isinstance(g, h5py.Group):
        cats = np.array([c.decode() if isinstance(c, bytes) else str(c) for c in g["categories"][:]])
        codes = g["codes"][:]
        out = np.empty(len(codes), dtype=object); m = codes >= 0
        out[m] = cats[codes[m]]; out[~m] = None
        return out
    return g[:]

donor  = col("Donor ID"); braak = col("Braak"); cog = col("Cognitive Status")
cls    = col("Class")
psp    = obs["Continuous Pseudo-progression Score"][:] if "Continuous Pseudo-progression Score" in obs else np.full(len(donor), np.nan)
xy     = f["obsm"]["X_spatial_raw"][:, :2].astype(np.float32)

X = f["X"]; n, p = X.shape
syn = np.zeros(n, np.float32); act = np.zeros(n, np.float32); blk = np.zeros(n, np.float32)
tot = np.zeros(n, np.float32)

STEP = 100_000
for a in range(0, n, STEP):
    b = min(a + STEP, n)
    blkX = X[a:b, :]
    syn[a:b] = blkX[:, sy_i].sum(1)
    act[a:b] = blkX[:, ac_i].sum(1)
    blk[a:b] = blkX[:, bl_i].sum(1)
    tot[a:b] = blkX.sum(1)
    if (a // STEP) % 5 == 0: print("  rows", b, flush=True)

df = pd.DataFrame({
    "donor": donor, "braak": braak, "cog": cog, "cls": cls, "psp": psp,
    "x": xy[:, 0], "y": xy[:, 1],
    "syn": syn, "act": act, "blank": blk, "total": tot,
})
df.to_parquet(os.path.join(OUT, "seaad_cells.parquet"), index=False)
print(df[["syn","act","blank","total"]].describe().to_string())
print("WROTE", os.path.join(OUT, "seaad_cells.parquet"))
f.close()
