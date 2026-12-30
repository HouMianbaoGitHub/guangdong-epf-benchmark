"""Stage 2(b): two-step RT model that also receives a DA price input (plan amendment 1).

Variants (XGB, same rolling protocol and 20-config search as round 1):
  fc   : gate-feasible. Adds the out-of-sample XGB DA forecast (hourly value and its day mean). On training and
         validation rows the DA forecast is out-of-fold: 5 contiguous folds, DA model with the configuration and tree
         count that round 1 chose for that refit. On test rows it is the round-1 DA forecast of the same seed.
  act  : later information set (after DA clearing, D-1 evening; NOT available at the 12:30 gate): adds the realised
         DA price (hourly and day mean). Exploratory; shows how much of RT is explained once DA is known.
python src/run_twostep.py --variant fc --seed 0 [--windows main second] [--jobs 12]
Writes out/<window>_xgb2<variant>[_s<seed>]_RT.csv.gz and _sel.json.
"""
import argparse, json, time
import numpy as np, pandas as pd
from joblib import Parallel, delayed
from run_baselines import load, refit_days, split, xgb_block, OUT


def oof_da(P, feats, R, sel, seed):
    import xgboost as xgb
    tr, va, day = split(P, R); fit = tr | va
    X = P[feats].values.astype(np.float32); y = P["DA"].values
    rows = np.where(fit)[0]; out = np.full(len(P), np.nan)
    for fold in np.array_split(rows, 5):
        keep = np.setdiff1d(rows, fold)
        m = xgb.XGBRegressor(n_estimators=sel["trees"], objective="reg:absoluteerror", tree_method="hist", n_jobs=2,
                             random_state=seed, **sel["cfg"]).fit(X[keep], y[keep])
        out[fold] = m.predict(X[fold])
    return out


def block(P, feats, R, e, variant, seed, sel, da_test, ncfg):
    Q = P.copy()
    if variant == "fc":
        h = oof_da(P, feats, R, sel, seed)
        te = (Q.index.normalize() >= R) & (Q.index.normalize() <= e)
        h[te] = da_test.reindex(Q.index[te]).values
    else:
        h = Q["DA"].values.copy()
    Q["da_in"] = h
    Q["da_in_daymean"] = pd.Series(h, index=Q.index).groupby(Q.index.normalize()).transform("mean").values
    return xgb_block(Q, feats + ["da_in", "da_in_daymean"], "RT", R, e, ncfg, seed)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--variant", choices=["fc", "act"], default="fc")
    ap.add_argument("--seed", type=int, default=0); ap.add_argument("--windows", nargs="+", default=["main", "second"])
    ap.add_argument("--jobs", type=int, default=12); ap.add_argument("--ncfg", type=int, default=20); a = ap.parse_args()
    P, feats = load(); sfx = "" if a.seed == 0 else f"_s{a.seed}"; name = f"xgb2{a.variant}{sfx}"
    for w in a.windows:
        blocks = refit_days(w); day = P.index.normalize()
        te_all = (day >= blocks[0][0]) & (day <= blocks[-1][1]); y = P.loc[te_all, "RT"]
        sel = {s["refit"]: s for s in json.load(open(OUT / f"{w}_xgb{sfx}_DA_sel.json"))}
        da_test = pd.read_csv(OUT / f"{w}_xgb{sfx}_DA.csv.gz", index_col=0, parse_dates=True)["pred"]
        t0 = time.time()
        res = Parallel(n_jobs=a.jobs)(delayed(block)(P, feats, R, e, a.variant, a.seed, sel[str(R.date())], da_test, a.ncfg) for R, e in blocks)
        pr = pd.Series(np.concatenate([r[0] for r in res]), index=np.concatenate([r[1] for r in res])).reindex(y.index)
        pd.DataFrame({"y": y, "pred": pr}).to_csv(OUT / f"{w}_{name}_RT.csv.gz")
        json.dump([r[2] for r in res], open(OUT / f"{w}_{name}_RT_sel.json", "w"), indent=1)
        print(w, name, "RT MAE", round(float((pr - y).abs().mean()), 2), f"{time.time() - t0:.0f}s", flush=True)
    print("ALL DONE", flush=True)


if __name__ == "__main__":
    main()
