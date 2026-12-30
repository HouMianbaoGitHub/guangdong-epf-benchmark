"""Round-1 baselines (PLAN.md): naive, LEAR and gradient-boosted trees for DA, RT and the spread S = DA - RT.

Rolling protocol: in each test window, refit every 30 days; at a refit on day R only labels of days <= R-7
are used; the last 28 of those days are the validation set for model selection, the rest train.
LEAR: one LASSO per hour (LassoLarsIC on asinh-scaled target and features); window set chosen on validation
from {all, 364, 182, 91} days x {aic, bic}. XGB: one model over all hours (MAE objective), 20 random
configurations chosen on validation, early stopping on validation.
Typhoon features are excluded here (retrospective).
python src/run_baselines.py [--windows main second] [--models naive lear xgb] [--jobs 8]
Writes out/<window>_<model>_<target>.csv.gz (ts, y, pred) and out/<window>_<model>_<target>_sel.json.
"""
import argparse, json, pathlib, time
import numpy as np, pandas as pd
from joblib import Parallel, delayed

ROOT = pathlib.Path(__file__).resolve().parents[1]
WORK = ROOT / "data" / "work"; OUT = ROOT / "out"; OUT.mkdir(exist_ok=True)
WINDOWS = {"main": ("2025-12-01", "2026-04-30"), "second": ("2025-07-01", "2025-10-31")}
TARGETS = ["DA", "RT", "S"]; REFIT = 30; LAG = 7; NVAL = 28


def load():
    P = pd.read_csv(WORK / "panel.csv.gz", index_col="ts", parse_dates=True)
    G = json.load(open(WORK / "features.json"))["groups"]
    feats = [c for g, cs in G.items() if g != "typhoon_retrospective" for c in cs]
    return P, feats


def refit_days(w):
    a, b = pd.Timestamp(WINDOWS[w][0]), pd.Timestamp(WINDOWS[w][1])
    starts = pd.date_range(a, b, freq=f"{REFIT}D")
    return [(s, min(s + pd.Timedelta(days=REFIT - 1), b)) for s in starts]


def split(P, R):
    """Label days available at the gate of refit day R: <= R-7. Returns train / validation masks on rows."""
    day = P.index.normalize(); last = R - pd.Timedelta(days=LAG)
    lab = (day <= last) & P[TARGETS].notna().all(axis=1)
    vstart = last - pd.Timedelta(days=NVAL - 1)
    return lab & (day < vstart), lab & (day >= vstart), day


# ---------------------------------------------------------------- LEAR
FALLBACK = []


def _lear_fit_predict(Xtr, ytr, Xte, crit):
    from sklearn.linear_model import LassoLarsIC
    mu, sd = Xtr.mean(0), Xtr.std(0) + 1e-9
    ym, ys = np.median(ytr), np.median(np.abs(ytr - np.median(ytr))) * 1.4826 + 1e-9
    keep = Xtr.std(0) > 1e-9                                       # drop constant columns
    f = lambda X: np.arcsinh((X[:, keep] - mu[keep]) / sd[keep]); A, z = f(Xtr), np.arcsinh((ytr - ym) / ys)
    try:
        m = LassoLarsIC(criterion=crit, max_iter=2000).fit(A, z)
    except ValueError:                                             # LARS degeneracy with collinear inputs
        FALLBACK.append(1)
        try:
            m = LassoLarsIC(criterion=crit, max_iter=2000).fit(A + np.random.default_rng(0).normal(0, 1e-6, A.shape), z)
        except ValueError:
            from sklearn.linear_model import LassoCV
            from sklearn.model_selection import TimeSeriesSplit
            m = LassoCV(cv=TimeSeriesSplit(5), max_iter=5000).fit(A, z)
    return np.sinh(m.predict(f(Xte))) * ys + ym


def lear_block(P, feats, tgt, R, end, sets):
    tr, va, day = split(P, R); te = (day >= R) & (day <= end)
    X = P[feats].ffill().fillna(0).values; y = P[tgt].values; hr = P.index.hour.values
    def run(trm, tem, win, crit):
        out = np.full(len(P), np.nan)
        if win: trm = trm & (day > day[trm].max() - pd.Timedelta(days=win))
        for h in range(24):
            a, b = trm & (hr == h), tem & (hr == h)
            if b.any(): out[b] = _lear_fit_predict(X[a], y[a], X[b], crit)
        return out
    score = {}
    for win, crit in sets:
        p = run(tr, va, win, crit); score[f"{win}_{crit}"] = float(np.nanmean(np.abs(p[va] - y[va])))
    best = min(score, key=score.get); win, crit = best.split("_"); win = int(win)
    p = run(tr | va, te, win, crit)
    return p[te], P.index[te], dict(refit=str(R.date()), val=score, best=best, fallbacks=len(FALLBACK))


# ---------------------------------------------------------------- XGB
def xgb_block(P, feats, tgt, R, end, ncfg, seed=0):
    import xgboost as xgb
    tr, va, day = split(P, R); te = (day >= R) & (day <= end)
    X = P[feats].values.astype(np.float32); y = P[tgt].values
    rng = np.random.default_rng(seed + int(R.strftime("%Y%m%d")))
    cfgs = [dict(max_depth=6, learning_rate=0.05, min_child_weight=10, subsample=0.8, colsample_bytree=0.8, reg_lambda=1.0, reg_alpha=0.0)]
    for _ in range(ncfg - 1):
        cfgs.append(dict(max_depth=int(rng.integers(3, 11)), learning_rate=float(np.exp(rng.uniform(np.log(0.01), np.log(0.2)))),
                         min_child_weight=float(np.exp(rng.uniform(0, np.log(100)))), subsample=float(rng.uniform(0.5, 1)),
                         colsample_bytree=float(rng.uniform(0.3, 1)), reg_lambda=float(np.exp(rng.uniform(np.log(0.1), np.log(30)))),
                         reg_alpha=float(np.exp(rng.uniform(np.log(1e-3), np.log(10))))))
    res = []
    for k, c in enumerate(cfgs):
        m = xgb.XGBRegressor(n_estimators=3000, objective="reg:absoluteerror", tree_method="hist", early_stopping_rounds=100,
                             n_jobs=2, random_state=seed, **c).fit(X[tr], y[tr], eval_set=[(X[va], y[va])], verbose=False)
        res.append((float(np.abs(m.predict(X[va]) - y[va]).mean()), k, m.best_iteration + 1))
    v, k, nt = min(res)
    m = xgb.XGBRegressor(n_estimators=nt, objective="reg:absoluteerror", tree_method="hist", n_jobs=2, random_state=seed,
                         **cfgs[k]).fit(X[tr | va], y[tr | va])
    return m.predict(X[te]), P.index[te], dict(refit=str(R.date()), val=v, cfg=cfgs[k], trees=nt, all_val=[r[0] for r in res])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--windows", nargs="+", default=["main", "second"])
    ap.add_argument("--models", nargs="+", default=["naive", "lear", "xgb"]); ap.add_argument("--jobs", type=int, default=8)
    ap.add_argument("--ncfg", type=int, default=20); ap.add_argument("--targets", nargs="+", default=TARGETS)
    ap.add_argument("--drop", nargs="*", default=[], help="feature columns to leave out (ablation)")
    ap.add_argument("--seed", type=int, default=0, help="XGB config-search and model seed")
    ap.add_argument("--tag", default="", help="suffix for model names in output files, e.g. _nores"); a = ap.parse_args()
    P, feats = load(); feats = [f for f in feats if f not in a.drop]; print("features", len(feats), "dropped", a.drop, flush=True)
    sets = [(w, c) for w in (0, 364, 182, 91) for c in ("aic", "bic")]
    for w in a.windows:
        blocks = refit_days(w); day = P.index.normalize()
        te_all = (day >= blocks[0][0]) & (day <= blocks[-1][1])
        for tgt in a.targets:
            y = P.loc[te_all, tgt]
            if "naive" in a.models:
                pd.DataFrame({"y": y, "pred": P.loc[te_all, f"px_{tgt}_d7"]}).to_csv(OUT / f"{w}_naive7_{tgt}.csv.gz")
                if tgt == "S": pd.DataFrame({"y": y, "pred": 0.0}).to_csv(OUT / f"{w}_zero_S.csv.gz")
            for mdl in ("lear", "xgb"):
                if mdl not in a.models: continue
                t0 = time.time()
                job = (lambda R, e: delayed(lear_block)(P, feats, tgt, R, e, sets)) if mdl == "lear" else (lambda R, e: delayed(xgb_block)(P, feats, tgt, R, e, a.ncfg, a.seed))
                res = Parallel(n_jobs=a.jobs)(job(R, e) for R, e in blocks)
                pr = pd.Series(np.concatenate([r[0] for r in res]), index=np.concatenate([r[1] for r in res]))
                pd.DataFrame({"y": y, "pred": pr.reindex(y.index)}).to_csv(OUT / f"{w}_{mdl}{a.tag}_{tgt}.csv.gz")
                json.dump([r[2] for r in res], open(OUT / f"{w}_{mdl}{a.tag}_{tgt}_sel.json", "w"), indent=1)
                print(w, mdl + a.tag, tgt, "MAE", round(float(np.abs(pr.reindex(y.index) - y).mean()), 2), f"{time.time() - t0:.0f}s", flush=True)
    print("ALL DONE", flush=True)


if __name__ == "__main__":
    main()
