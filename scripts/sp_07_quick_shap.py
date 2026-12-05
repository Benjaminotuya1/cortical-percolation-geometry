"""Fast companion: SHAP ranking on the donor table + cell-level CV inflation."""
import numpy as np, pandas as pd, os, warnings
warnings.filterwarnings("ignore")
OUT = r"C:\Users\otuya\Doubao\chats\2026-11-30\new-chat-5\rev_work"
import xgboost as xgb, shap
from sklearn.model_selection import KFold, GroupKFold
from sklearn.metrics import roc_auc_score
from scipy.stats import spearmanr

df = pd.read_parquet(os.path.join(OUT, "seaad_cells.parquet"))
ROMAN = {"Braak 0":0,"Braak I":1,"Braak II":2,"Braak III":3,"Braak IV":4,"Braak V":5,"Braak VI":6}
per = pd.read_csv(os.path.join(OUT, "seaad_percolation.csv"))
mor = pd.read_csv(os.path.join(OUT, "seaad_moran.csv"))

agg = df.groupby("donor").agg(
    n_cells=("donor","size"),
    syn_ratio=("syn","mean"), act_ratio=("act","mean"),
    blank_ratio=("blank","mean"),
    xspan=("x", lambda s: s.max()-s.min()), yspan=("y", lambda s: s.max()-s.min()),
).reset_index()
agg["density"] = agg.n_cells/(agg.xspan*agg.yspan)
for frac, name in [("Neuronal: Glutamatergic","f_glut"),("Neuronal: GABAergic","f_gaba"),
                   ("Non-neuronal and Non-neural","f_non")]:
    a = df[df.cls==frac].groupby("donor").size().rename(name)
    agg = agg.merge(a, left_on="donor", right_index=True, how="left")
agg = agg.fillna(0)
agg = agg.merge(per[["donor","braak","fc_random","d_syn_low","d_act_high","nn_dist"]], on="donor")
agg = agg.merge(mor[["donor","moran_brain"]], on="donor").dropna(subset=["braak"])
agg = agg.sort_values("braak").reset_index(drop=True)

feats = ["nn_dist","density","fc_random","d_syn_low","d_act_high","moran_brain",
         "syn_ratio","act_ratio","blank_ratio","f_glut","f_gaba","f_non","n_cells"]
X = agg[feats].to_numpy(float); y = agg["braak"].to_numpy(float)
m = xgb.XGBRegressor(n_estimators=300, max_depth=2, learning_rate=0.05, subsample=0.8,
                     colsample_bytree=0.8, reg_lambda=1.0, random_state=0, n_jobs=4)
m.fit(X, y, verbose=False)
sv = shap.TreeExplainer(m).shap_values(X)
imp = pd.DataFrame({"feature": feats, "mean_abs_shap": np.abs(sv).mean(0)})
imp["share"] = imp.mean_abs_shap/imp.mean_abs_shap.sum()
imp = imp.sort_values("mean_abs_shap", ascending=False)
print("SHAP attribution on in-sample fit (note: in-sample, not out-of-sample):")
print(imp.to_string(index=False))
imp.to_csv(os.path.join(OUT, "seaad_shap_importance.csv"), index=False)

df = pd.read_parquet(os.path.join(OUT, "seaad_cells.parquet"))
ROMAN = {"Braak 0":0,"Braak I":1,"Braak II":2,"Braak III":3,"Braak IV":4,"Braak V":5,"Braak VI":6}
df["braak_n"] = df["braak"].map(ROMAN)
sub = df.sample(n=200_000, random_state=0).copy()
sub["y"] = (sub["braak_n"] >= 4).astype(int)
sub["cls_c"] = sub["cls"].astype("category").cat.codes
Xc = sub[["syn","act","blank","total","x","y","cls_c"]].to_numpy(float)
yc = sub["y"].to_numpy(int); g = sub["donor"].to_numpy()

def run(splitter):
    a = []
    for tr, te in splitter.split(Xc, yc, g):
        mm = xgb.XGBClassifier(n_estimators=200, max_depth=3, learning_rate=0.1, subsample=0.8,
                               colsample_bytree=0.8, random_state=0, n_jobs=4, eval_metric="logloss")
        mm.fit(Xc[tr], yc[tr], verbose=False)
        a.append(roc_auc_score(yc[te], mm.predict_proba(Xc[te])[:,1]))
    return np.array(a)

r = run(KFold(5, shuffle=True, random_state=0))
gg = run(GroupKFold(5))
print(f"\ncell-level, target Braak>=4")
print(f"  random 5-fold AUC = {r.mean():.3f}   folds {np.round(r,3)}")
print(f"  donor-grouped AUC = {gg.mean():.3f}   folds {np.round(gg,3)}")
print(f"  inflation        = {r.mean()-gg.mean():+.3f}")

print("\nsame test WITHOUT coordinates (x,y fingerprint the donor -> leakage):")
Xc2 = sub[["syn","act","blank","total","cls_c"]].to_numpy(float)
def run2(splitter):
    a = []
    for tr, te in splitter.split(Xc2, yc, g):
        mm = xgb.XGBClassifier(n_estimators=200, max_depth=3, learning_rate=0.1, subsample=0.8,
                               colsample_bytree=0.8, random_state=0, n_jobs=4, eval_metric="logloss")
        mm.fit(Xc2[tr], yc[tr], verbose=False)
        a.append(roc_auc_score(yc[te], mm.predict_proba(Xc2[te])[:,1]))
    return np.array(a)
r2 = run2(KFold(5, shuffle=True, random_state=0)); g2 = run2(GroupKFold(5))
print(f"  random 5-fold AUC = {r2.mean():.3f}   folds {np.round(r2,3)}")
print(f"  donor-grouped AUC = {g2.mean():.3f}   folds {np.round(g2,3)}")
print(f"  inflation        = {r2.mean()-g2.mean():+.3f}")

agg.to_csv(os.path.join(OUT, "seaad_donor_features.csv"), index=False)
