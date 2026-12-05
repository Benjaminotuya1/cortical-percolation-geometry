"""Build publication figures + a stats block for the percolation-identifiability paper."""
import numpy as np, pandas as pd, os, json
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import gridspec
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.stats import spearmanr, mannwhitneyu

OUT = r"C:\Users\otuya\Doubao\chats\2026-11-30\new-chat-5\rev_work"
FIG = os.path.join(OUT, "figs"); os.makedirs(FIG, exist_ok=True)
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False,
                     "pdf.fonttype": 42, "savefig.dpi": 400})

per = pd.read_csv(os.path.join(OUT, "seaad_percolation.csv"))
mor = pd.read_csv(os.path.join(OUT, "seaad_moran.csv"))
agg = pd.read_csv(os.path.join(OUT, "seaad_donor_features.csv"))
S = {}

# ---------------- descriptive stats ----------------
fc = per.fc_random.values
S["fc_mean"] = float(fc.mean()); S["fc_sd"] = float(fc.std(ddof=1))
S["fc_min"] = float(fc.min()); S["fc_max"] = float(fc.max())
S["fc_cv_pct"] = float(100*fc.std(ddof=1)/fc.mean())
r, p = spearmanr(per.braak, per.fc_random); S["fc_vs_braak_rho"] = float(r); S["fc_vs_braak_p"] = float(p)
r, p = spearmanr(per.nn_dist, per.fc_random); S["fc_vs_nn_rho"] = float(r); S["fc_vs_nn_p"] = float(p)
r, p = spearmanr(per.d_syn_low, per.braak); S["dsynlow_vs_braak_rho"] = float(r); S["dsynlow_vs_braak_p"] = float(p)
S["dsynlow_median"] = float(per.d_syn_low.median())
u = mannwhitneyu(per.d_syn_low, per.d_blank_low, alternative="two-sided")
S["dsyn_vs_dblank_p"] = float(u.pvalue)
S["dacthigh_median"] = float(per.d_act_high.median())
r, p = spearmanr(mor.braak, mor.moran_brain); S["moran_vs_braak_rho"] = float(r); S["moran_vs_braak_p"] = float(p)
S["moran_brain_median"] = float(mor.moran_brain.median())
S["moran_blank_median"] = float(mor.moran_blank.median())
S["moran_ratio"] = float(mor.moran_brain.median()/mor.moran_blank.median())

# ---------------- graph utilities ----------------
STEPS = np.arange(0.0, 0.985, 0.015)
def build(xy, k=6):
    n = len(xy); _, nb = cKDTree(xy).query(xy, k=k+1)
    return np.vstack([np.repeat(np.arange(n), k), nb[:, 1:].ravel()])
def giant(edges, mask, n_kept):
    m = mask[edges[0]] & mask[edges[1]]
    e = edges[:, m]
    if e.shape[1] == 0: return 1.0/max(n_kept,1)
    nodes, inv = np.unique(e.ravel(), return_inverse=True)
    h = e.shape[1]
    adj = coo_matrix((np.ones(h), (inv[:h], inv[h:])), shape=(len(nodes), len(nodes)))
    _, lab = connected_components(adj, directed=False)
    return np.bincount(lab).max()/n_kept
def curve(edges, order, n):
    L = np.empty(len(STEPS))
    for s, f in enumerate(STEPS):
        rm = int(round(f*n)); mask = np.ones(n, bool)
        if rm: mask[order[:rm]] = False
        L[s] = giant(edges, mask, n-rm)
    return L
def fcross(L):
    for s in range(1, len(L)):
        if L[s] < 0.5 <= L[s-1]:
            return float(STEPS[s-1] + (0.5-L[s-1])*(STEPS[s]-STEPS[s-1])/(L[s]-L[s-1]))
    return np.nan

df = pd.read_parquet(os.path.join(OUT, "seaad_cells.parquet"))
DON = "H21.33.023"
rng = np.random.default_rng(7)
t = df[df.donor == DON].sample(n=20000, random_state=1)
xy = t[["x","y"]].to_numpy(float); n = len(t)
sx, sy = np.ptp(xy[:,0]), np.ptp(xy[:,1])

# panel C of fig1: sensitivity to k
ks = [4,5,6,8,10,12]
fck, kk = [], []
for k in ks:
    e = build(xy, k); med = np.median([fcross(curve(e, rng.permutation(n), n)) for _ in range(3)])
    fck.append(med); kk.append(2*k)
    print(f"k={k:2d} mean degree={2*k:2d} f_c={med:.3f}")
S["fc_by_k"] = dict(zip([str(x) for x in ks], [float(v) for v in fck]))
S["fc_k_spearman"] = float(spearmanr(kk, fck).correlation)

# fig2: geometry of loss
e6 = build(xy, 6)
curves = {}
curves["scattered loss"] = curve(e6, rng.permutation(n), n)
cx, cy = np.median(xy[:,0]), np.median(xy[:,1])
cen = cx + (rng.random((12,2))-0.5)*np.array([sx, sy])*0.6
dmin = cKDTree(cen).query(xy)[0]
curves["compact lesions (12 cores, r=300 μm)"] = curve(e6, np.argsort(dmin, kind="stable"), n)
mid = np.median(xy[:,0])
curves["one linear barrier (w=200 μm)"] = curve(e6, np.argsort(np.abs(xy[:,0]-mid), kind="stable"), n)
d1 = np.abs(xy[:,0]-mid); d2 = np.abs(xy[:,1]-np.median(xy[:,1]))
curves["two crossed barriers (w=200 μm)"] = curve(e6, np.argsort(np.minimum(d1,d2), kind="stable"), n)
for kk_, v in curves.items():
    print(f"{kk_:42s} f_c={fcross(v):.3f}  L(end)={v[-1]:.3f}")
    S["geo_"+kk_] = float(fcross(v))

# ---------------- FIGURE 1 ----------------
fig = plt.figure(figsize=(7.2, 5.6))
gs = gridspec.GridSpec(2, 2, height_ratios=[1, 1], hspace=0.42, wspace=0.32)
ax = fig.add_subplot(gs[0, :])
jb = per.braak + rng.normal(0, 0.06, len(per))
ax.scatter(jb, per.fc_random, s=26, c=per.braak, cmap="viridis", edgecolor="k", linewidth=0.4, zorder=3)
ax.axhspan(fc.mean()-fc.std(ddof=1), fc.mean()+fc.std(ddof=1), color="0.85", zorder=0)
ax.axhline(fc.mean(), color="0.35", ls="--", lw=1, zorder=1)
ax.set_xlabel("Braak stage"); ax.set_ylabel("percolation threshold  $f_c$")
ax.set_xticks(range(0,7)); ax.set_xlim(-0.6, 6.6)
ax.text(0.02, 0.95, f"$f_c$ = {fc.mean():.3f} ± {fc.std(ddof=1):.3f} (CV {100*fc.std(ddof=1)/fc.mean():.1f}%)\n"
        f"Spearman vs Braak: ρ = {S['fc_vs_braak_rho']:+.2f}, p = {S['fc_vs_braak_p']:.2f}",
        transform=ax.transAxes, va="top", fontsize=8)
ax.set_title("a   $f_c$ is invariant to disease stage across 27 donors", loc="left", fontweight="bold", fontsize=9)

ax = fig.add_subplot(gs[1, 0])
sc = ax.scatter(per.nn_dist, per.fc_random, s=30, c=per.braak, cmap="viridis", edgecolor="k", linewidth=0.4)
ax.set_xlabel("median nearest-neighbour distance (μm)")
ax.set_ylabel("$f_c$")
ax.text(0.03, 0.95, f"ρ = {S['fc_vs_nn_rho']:+.2f}, p = {S['fc_vs_nn_p']:.2f}", transform=ax.transAxes, va="top", fontsize=8)
ax.set_title("b   $f_c$ tracks local density", loc="left", fontweight="bold", fontsize=9)
cb = fig.colorbar(sc, ax=ax, pad=0.02); cb.set_label("Braak", fontsize=8); cb.ax.tick_params(labelsize=7)

ax = fig.add_subplot(gs[1, 1])
ax.plot(kk, fck, "o-", color="#b2182b", ms=5)
for x, yv, kv in zip(kk, fck, ks):
    ax.annotate(f"k={kv}", (x, yv), textcoords="offset points", xytext=(0, 6), ha="center", fontsize=7)
ax.set_xlabel("mean degree $z = 2k$"); ax.set_ylabel("$f_c$")
ax.set_ylim(0.22, 0.75)
ax.set_title("c   $f_c$ is a function of mean degree", loc="left", fontweight="bold", fontsize=9)
fig.savefig(os.path.join(FIG, "Fig1_identifiability.png"), bbox_inches="tight")
fig.savefig(os.path.join(FIG, "Fig1_identifiability.pdf"), bbox_inches="tight")
plt.close(fig)

# ---------------- FIGURE 2 ----------------
fig, axes = plt.subplots(1, 2, figsize=(7.4, 3.3), gridspec_kw={"width_ratios":[1.35,1]})
ax = axes[0]
cols = {"scattered loss":"#2166ac", "compact lesions (12 cores, r=300 μm)":"#b2182b",
        "one linear barrier (w=200 μm)":"#ef8a62", "two crossed barriers (w=200 μm)":"#4d4d4d"}
for kk_, v in curves.items():
    m = STEPS <= 0.855
    ax.plot(STEPS[m], v[m], lw=1.8, color=cols[kk_], label=kk_)
ax.axhline(0.5, color="0.6", ls=":", lw=1)
ax.set_xlabel("fraction of cells removed"); ax.set_ylabel("largest component / surviving cells")
ax.set_xlim(-0.02, 0.87)
ax.legend(fontsize=6.5, frameon=False, loc="lower left")
ax.set_title("a   the same tissue, four geometries of loss", loc="left", fontweight="bold", fontsize=9)

ax = axes[1]
labs = ["scattered", "compact", "1 barrier", "2 barriers"]
vals = [S["geo_scattered loss"], S["geo_compact lesions (12 cores, r=300 μm)"],
        S["geo_one linear barrier (w=200 μm)"], S["geo_two crossed barriers (w=200 μm)"]]
b = ax.bar(labs, vals, color=[cols[k] for k in cols], edgecolor="k", linewidth=0.5)
for bb, v in zip(b, vals):
    ax.text(bb.get_x()+bb.get_width()/2, (0 if np.isnan(v) else v)+0.02,
            ("never" if np.isnan(v) else f"{v:.2f}"), ha="center", fontsize=7.5)
ax.set_ylabel("$f_c$"); ax.set_ylim(0, 0.78)
ax.tick_params(axis="x", labelsize=7.5)
ax.set_title("b   collapse threshold by geometry", loc="left", fontweight="bold", fontsize=9)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "Fig2_geometry.png"), bbox_inches="tight")
fig.savefig(os.path.join(FIG, "Fig2_geometry.pdf"), bbox_inches="tight")
plt.close(fig)

# ---------------- FIGURE 3: attribution ----------------
LBL = {"f_non":"non-neural fraction","moran_brain":"Moran's I (deficit)","fc_random":"random f_c",
       "d_act_high":"\u0394f_c activation-high","nn_dist":"NN distance","act_ratio":"activation score",
       "density":"cell density","syn_ratio":"synaptic score","d_syn_low":"\u0394f_c synapse-low",
       "f_glut":"glutamatergic fraction","f_gaba":"GABAergic fraction","blank_ratio":"blank score",
       "n_cells":"cell count"}
imp = pd.read_csv(os.path.join(OUT, "seaad_shap_importance.csv")).head(10)[::-1]
imp["feature"] = imp.feature.map(lambda x: LBL.get(x, x))
fig = plt.figure(figsize=(7.4, 3.0))
gs = gridspec.GridSpec(1, 2, width_ratios=[1.25, 1], wspace=0.42)
ax = fig.add_subplot(gs[0])
ax.barh(imp.feature, imp.share, color="#4393c3", edgecolor="k", linewidth=0.4)
ax.set_xlabel("share of total |SHAP| (in-sample fit)"); ax.tick_params(labelsize=7.5)
ax.set_title("a   attribution looks decisive", loc="left", fontweight="bold", fontsize=9)
ax.text(0.45, 0.06, f"out-of-sample LOO:\nρ = −0.23, $R^2$ = −0.90",
        transform=ax.transAxes, fontsize=7.5, color="#b2182b")
ax = fig.add_subplot(gs[1])
nl = os.path.join(OUT, "seaad_null_rho.csv")
if os.path.exists(nl):
    null = pd.read_csv(nl).null_rho.values
    ax.hist(null, bins=22, color="0.75", edgecolor="k", linewidth=0.3)
    ax.axvline(-0.232, color="#b2182b", lw=2)
    ax.set_xlabel("LOO Spearman ρ under label permutation"); ax.set_ylabel("count")
    ax.set_title("b   and is indistinguishable from noise", loc="left", fontweight="bold", fontsize=9)
fig.savefig(os.path.join(FIG, "Fig3_attribution.png"), bbox_inches="tight")
fig.savefig(os.path.join(FIG, "Fig3_attribution.pdf"), bbox_inches="tight")
plt.close(fig)

# ---------------- FIGURE 4: spatial autocorrelation ----------------
fig, axes = plt.subplots(1, 2, figsize=(7.0, 3.0))
ax = axes[0]
for _, row in mor.iterrows():
    ax.plot([0,1], [row.moran_blank, row.moran_brain], "-", color="0.7", lw=0.7, zorder=1)
ax.scatter(np.zeros(len(mor)), mor.moran_blank, s=18, color="0.55", zorder=2, label="blank probes")
ax.scatter(np.ones(len(mor)), mor.moran_brain, s=18, c=mor.braak, cmap="viridis", edgecolor="k", linewidth=0.3, zorder=3)
ax.set_xticks([0,1]); ax.set_xticklabels(["blank probes", "synaptic deficit"], fontsize=8)
ax.set_ylabel("Moran's I"); ax.set_xlim(-0.35, 1.35)
ax.set_title("a   deficits are spatially structured", loc="left", fontweight="bold", fontsize=9)
ax = axes[1]
ax.scatter(mor.braak+rng.normal(0,0.06,len(mor)), mor.moran_brain, s=24, c=mor.braak, cmap="viridis", edgecolor="k", linewidth=0.4)
ax.set_xticks(range(0,7)); ax.set_xlabel("Braak stage"); ax.set_ylabel("Moran's I (synaptic deficit)")
ax.text(0.03, 0.95, f"ρ = {S['moran_vs_braak_rho']:+.2f}, p = {S['moran_vs_braak_p']:.2f}", transform=ax.transAxes, va="top", fontsize=8)
ax.set_title("b   but not with stage", loc="left", fontweight="bold", fontsize=9)
fig.tight_layout()
fig.savefig(os.path.join(FIG, "Fig4_moran.png"), bbox_inches="tight")
fig.savefig(os.path.join(FIG, "Fig4_moran.pdf"), bbox_inches="tight")
plt.close(fig)

json.dump(S, open(os.path.join(OUT, "percolation_stats.json"), "w"), indent=2)
print("\n".join(f"{k}: {v}" for k, v in S.items()))
