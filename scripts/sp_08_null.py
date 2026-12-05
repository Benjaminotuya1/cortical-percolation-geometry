"""Lean permutation null + bootstrap SHAP-ranking stability (n=27 regime)."""
import numpy as np, pandas as pd, os, warnings
warnings.filterwarnings("ignore")
OUT = r"C:\Users\otuya\Doubao\chats\2026-11-30\new-chat-5\rev_work"
import xgboost as xgb, shap
from sklearn.model_selection import LeaveOneOut
from scipy.stats import spearmanr

agg = pd.read_csv(os.path.join(OUT, "seaad_donor_features.csv"))
feats = ["nn_dist","density","fc_random","d_syn_low","d_act_high","moran_brain",
         "syn_ratio","act_ratio","blank_ratio","f_glut","f_gaba","f_non","n_cells"]
X = agg[feats].to_numpy(float); y = agg["braak"].to_numpy(float)
loo = list(LeaveOneOut().split(X))

def loo_rho(Xd, yd):
    pred = np.zeros(len(yd))
    for tr, te in loo:
        m = xgb.XGBRegressor(n_estimators=120, max_depth=2, learning_rate=0.06,
                             subsample=0.8, colsample_bytree=0.8, reg_lambda=1.0,
                             random_state=0, n_jobs=4, verbosity=0)
        m.fit(Xd[tr], yd[tr])
        pred[te] = m.predict(Xd[te])
    r, _ = spearmanr(pred, yd)
    return r

obs = loo_rho(X, y)
rng = np.random.default_rng(0)
NPERM = 200
null = np.array([loo_rho(X, rng.permutation(y)) for _ in range(NPERM)])
p = (np.sum(null >= obs) + 1) / (NPERM + 1)
print(f"observed LOO rho = {obs:+.3f}")
print(f"permutation null: mean {null.mean():+.3f}  sd {null.std():.3f}  "
      f"95% [{np.quantile(null,.025):+.3f}, {np.quantile(null,.975):+.3f}]")
print(f"permutation p (one-sided, >=) = {p:.3f}   n_perm={NPERM}")

# bootstrap SHAP ranking stability
ranks = []
for b in range(100):
    idx = rng.choice(len(y), len(y), replace=True)
    m = xgb.XGBRegressor(n_estimators=250, max_depth=2, learning_rate=0.05, subsample=0.8,
                         colsample_bytree=0.8, reg_lambda=1.0, random_state=0, n_jobs=4,
                         verbosity=0)
    m.fit(X[idx], y[idx])
    sv = shap.TreeExplainer(m).shap_values(X[idx])
    imp = np.abs(sv).mean(0)
    ranks.append(pd.Series(imp).rank(ascending=False).to_numpy())
R = np.vstack(ranks)
tab = pd.DataFrame({"feature": feats, "median_rank": np.median(R,0),
                    "IQR": np.subtract(*np.percentile(R,[75,25],axis=0)),
                    "top3_freq": (R <= 3).mean(0),
                    "top1_freq": (R == 1).mean(0)}).sort_values("median_rank")
print("\nBootstrap rank stability of SHAP attribution (100 resamples):")
print(tab.to_string(index=False, float_format=lambda v: f"{v:.2f}"))
tab.to_csv(os.path.join(OUT, "seaad_shap_stability.csv"), index=False)
pd.DataFrame({"null_rho": null}).to_csv(os.path.join(OUT, "seaad_null_rho.csv"), index=False)
