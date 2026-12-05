"""Stage 14: the four loss geometries, repeated on every donor.

sp_05 demonstrated the geometry result on one well-sampled donor. A reviewer's first
objection to that is n = 1, so this script repeats the whole experiment on all 27 donors
and reports paired statistics. Output: seaad_geometry_all.csv
"""
import numpy as np, pandas as pd, os, json
from scipy.spatial import cKDTree
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.stats import wilcoxon, spearmanr

OUT = r"C:\Users\otuya\Doubao\chats\2026-11-30\new-chat-5\rev_work"
df = pd.read_parquet(os.path.join(OUT, "seaad_cells.parquet"))
STEPS = np.arange(0.0, 0.98, 0.02)
rng = np.random.default_rng(2026)
NMAX = 20000
REPS = 3

def giant(edges, mask, n_kept):
    m = mask[edges[0]] & mask[edges[1]]
    e = edges[:, m]
    if e.shape[1] == 0:
        return 1.0 / max(n_kept, 1)
    nodes, inv = np.unique(e.ravel(), return_inverse=True)
    h = e.shape[1]
    adj = coo_matrix((np.ones(h), (inv[:h], inv[h:])), shape=(len(nodes), len(nodes)))
    _, lab = connected_components(adj, directed=False)
    return np.bincount(lab).max() / n_kept

def curve(edges, order, n):
    L = np.empty(len(STEPS))
    for s, f in enumerate(STEPS):
        rm = int(round(f * n))
        mask = np.ones(n, bool)
        if rm:
            mask[order[:rm]] = False
        L[s] = giant(edges, mask, n - rm)
    return L

def f_c(L):
    """first crossing of L = 0.5, requiring it to persist (guard against end effects)"""
    for s in range(1, len(L)):
        if L[s] < 0.5 <= L[s - 1]:
            if s + 2 < len(L) and L[min(s + 2, len(L) - 1)] >= 0.5:
                continue
            return float(STEPS[s - 1] + (0.5 - L[s - 1]) * (STEPS[s] - STEPS[s - 1]) / (L[s] - L[s - 1]))
    return np.nan

def build(xy, k=6):
    n = len(xy)
    _, nb = cKDTree(xy).query(xy, k=k + 1)
    return np.vstack([np.repeat(np.arange(n), k), nb[:, 1:].ravel()])

rows = []
donors = sorted(df.donor.unique())
for di, donor in enumerate(donors, 1):
    t = df[df.donor == donor]
    if len(t) > NMAX:
        t = t.sample(n=NMAX, random_state=1)
    xy = t[["x", "y"]].to_numpy(float)
    n = len(t)
    e = build(xy, 6)
    sx = xy[:, 0].max() - xy[:, 0].min()
    sy = xy[:, 1].max() - xy[:, 1].min()

    fc_rand = float(np.median([f_c(curve(e, rng.permutation(n), n)) for _ in range(REPS)]))

    comp = []
    for _ in range(REPS):
        centres = np.column_stack([np.median(xy[:, 0]) + (rng.random(12) - .5) * sx * .6,
                                   np.median(xy[:, 1]) + (rng.random(12) - .5) * sy * .6])
        order = np.argsort(cKDTree(centres).query(xy)[0], kind="stable")
        comp.append(f_c(curve(e, order, n)))
    fc_comp = float(np.nanmedian(comp))

    order = np.argsort(np.abs(xy[:, 0] - np.median(xy[:, 0])), kind="stable")
    Ls = curve(e, order, n)
    fc_single = f_c(Ls)
    end_single = float(Ls[-1])

    d1 = np.abs(xy[:, 0] - np.median(xy[:, 0]))
    d2 = np.abs(xy[:, 1] - np.median(xy[:, 1]))
    order = np.argsort(np.minimum(d1, d2), kind="stable")
    Lt = curve(e, order, n)
    fc_two = f_c(Lt)
    end_two = float(Lt[-1])

    braak = int(str(t.braak.iloc[0]).replace("Braak", "").replace("0", "0").strip()
                .replace("I", "1").replace("V", "5").replace("X", "10")) if False else t.braak.iloc[0]
    rows.append(dict(donor=donor, braak=braak, n=n, span_x=sx, span_y=sy,
                     fc_random=fc_rand, fc_compact=fc_comp,
                     fc_single=fc_single, end_single=end_single,
                     fc_two=fc_two, end_two=end_two))
    print("%2d/%d %-12s n=%5d  rand %.3f  compact %.3f  single %s (end %.3f)  two %.3f"
          % (di, len(donors), donor, n, fc_rand, fc_comp,
             "none" if np.isnan(fc_single) else "%.3f" % fc_single, end_single,
             -1 if np.isnan(fc_two) else fc_two), flush=True)

R = pd.DataFrame(rows)
R.to_csv(os.path.join(OUT, "seaad_geometry_all.csv"), index=False)

# ---- paired statistics ----
ok = R.dropna(subset=["fc_random", "fc_compact"])
w = wilcoxon(ok.fc_compact - ok.fc_random)
print("\ncompact vs random: median diff %+.4f, Wilcoxon p = %.4g (n=%d)"
      % ((ok.fc_compact - ok.fc_random).median(), w.pvalue, len(ok)))
print("donors where compact raised the threshold: %d / %d"
      % ((ok.fc_compact > ok.fc_random).sum(), len(ok)))
nn = R.fc_single.isna().sum()
print("single barrier produced no crossing in %d / %d donors" % (nn, len(R)))
print("single barrier end component: median %.3f, range %.3f-%.3f"
      % (R.end_single.median(), R.end_single.min(), R.end_single.max()))
tw = R.dropna(subset=["fc_two"])
print("two barriers: median f_c %.3f, range %.3f-%.3f, collapsed in %d / %d"
      % (tw.fc_two.median(), tw.fc_two.min(), tw.fc_two.max(),
         (tw.fc_two < tw.fc_random).sum(), len(tw)))

ST = {"geo_all_n": int(len(R)),
      "geo_all_compact_gt_random": int((ok.fc_compact > ok.fc_random).sum()),
      "geo_all_compact_p": float(w.pvalue),
      "geo_all_compact_delta_median": float((ok.fc_compact - ok.fc_random).median()),
      "geo_all_single_no_cross": int(nn),
      "geo_all_single_end_median": float(R.end_single.median()),
      "geo_all_two_median": float(tw.fc_two.median()),
      "geo_all_two_min": float(tw.fc_two.min()),
      "geo_all_two_max": float(tw.fc_two.max()),
      "geo_all_two_below_random": int((tw.fc_two < tw.fc_random).sum())}
try:
    bs = R.braak.astype(str).str.replace("Braak ", "")
    num = bs.map({"0": 0, "I": 1, "II": 2, "III": 3, "IV": 4, "V": 5, "VI": 6})
    for col in ["fc_random", "fc_compact", "fc_two"]:
        d = R.dropna(subset=[col])
        rho, p = spearmanr(num.loc[d.index].astype(float), d[col])
        ST["geo_all_%s_vs_braak_rho" % col] = float(rho)
        ST["geo_all_%s_vs_braak_p" % col] = float(p)
        print("%s vs Braak: rho %+.2f, p %.3f" % (col, rho, p))
except Exception as e:
    print("braak corr skipped:", e)

json.dump(ST, open(os.path.join(OUT, "geometry_all_stats.json"), "w"), indent=2)
print("\nsaved seaad_geometry_all.csv and geometry_all_stats.json")
