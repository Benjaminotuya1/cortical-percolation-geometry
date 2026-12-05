"""Stage 1: metadata + coordinate audit of SEA-AD MTG MERFISH h5ad.
No full matrix load. Writes a donor-level table for the percolation stage.
"""
import h5py, numpy as np, pandas as pd, json, os

PATH = r"C:\Users\otuya\Downloads\Papers for publication\Under consideration\Spatial Transcritomics\Reanalysis_2026\data\SEAAD_MTG_MERFISH.2024-12-11.h5ad"
OUT = r"C:\Users\otuya\Doubao\chats\2026-11-30\new-chat-5\rev_work"

f = h5py.File(PATH, "r")
obs = f["obs"]

def cat_col(g):
    """Decode an anndata categorical column into string labels."""
    if isinstance(g, h5py.Group):
        cats = g["categories"][:]
        codes = g["codes"][:]
        cats = np.array([c.decode() if isinstance(c, bytes) else str(c) for c in cats])
        out = np.empty(len(codes), dtype=object)
        mask = codes >= 0
        out[mask] = cats[codes[mask]]
        out[~mask] = None
        return out
    vals = g[:]
    if vals.dtype.kind in ("S", "O"):
        return np.array([v.decode() if isinstance(v, bytes) else str(v) for v in vals], dtype=object)
    return vals

def num_col(g):
    if isinstance(g, h5py.Group):  # categorical numeric
        cats = g["categories"][:]
        codes = g["codes"][:]
        out = np.full(len(codes), np.nan)
        m = codes >= 0
        out[m] = cats[codes[m]]
        return out
    return g[:]

want = ["Donor ID", "Braak", "CERAD score", "Cognitive Status",
        "Overall AD neuropathological Change", "Continuous Pseudo-progression Score",
        "Age at Death", "Gender", "APOE4 Status", "Class", "Subclass",
        "Genes detected", "Cell volume", "Depth from pia"]

df = pd.DataFrame(index=np.arange(obs["_index"].shape[0]))
for k in want:
    if k not in obs:
        print("MISSING", k)
        continue
    g = obs[k]
    try:
        df[k] = cat_col(g) if isinstance(g, h5py.Group) else num_col(g)
    except Exception as e:
        print("fail", k, e)

# coordinates
for key in ["X_spatial_raw", "X_spatial_tiled", "spatial"]:
    if key in f["obsm"]:
        arr = f["obsm"][key]
        print(key, "shape", arr.shape, "dtype", arr.dtype)
        if arr.shape[1] >= 2 and arr.shape[0] == len(df):
            xy = arr[:, :2].astype(np.float64)
            df["x"] = xy[:, 0]
            df["y"] = xy[:, 1]
            print("  x range", np.nanmin(xy[:, 0]), np.nanmax(xy[:, 0]))
            print("  y range", np.nanmin(xy[:, 1]), np.nanmax(xy[:, 1]))
        break

print("\ncells:", len(df))
print("donors:", df["Donor ID"].nunique())

g = df.groupby("Donor ID").agg(
    n=("Donor ID", "size"),
    braak=("Braak", "first"),
    cerad=("CERAD score", "first"),
    cog=("Cognitive Status", "first"),
    age=("Age at Death", "first"),
    psp=("Continuous Pseudo-progression Score", "first"),
    xmin=("x", "min"), xmax=("x", "max"),
    ymin=("y", "min"), ymax=("y", "max"),
).sort_values("braak")
pd.set_option("display.width", 250)
print(g.to_string())
g.to_csv(os.path.join(OUT, "seaad_donor_table.csv"))
print("\nBraak distribution over donors:")
print(df.groupby("Braak")["Donor ID"].nunique())
print("\nCell class shares (top):")
print(df["Class"].value_counts().head(12))
f.close()
print("\nWROTE", os.path.join(OUT, "seaad_donor_table.csv"))
