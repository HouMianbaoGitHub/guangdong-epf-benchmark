"""Build docs/data.json for the static results site (three tabs: DA / RT / spread and relation).
Reads results/*.csv and out-of-sample forecasts in out/. Run after the evaluation scripts:
    python src/build_site.py"""
import json, pathlib
import numpy as np, pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]; OUT = ROOT / "out"; RES = ROOT / "results"; DOCS = ROOT / "docs"
WINDOWS = ("main", "second"); TARGETS = ("DA", "RT", "S")
r2 = lambda x: None if x is None or (isinstance(x, float) and not np.isfinite(x)) else round(float(x), 2)


def load(w, m, t):
    f = OUT / f"{w}_{m}_{t}.csv.gz"
    return pd.read_csv(f, index_col=0, parse_dates=True) if f.exists() else None


def xgb3(w, t, base="xgb"):
    P = [load(w, m, t) for m in (base, base + "_s1", base + "_s2")]
    if any(p is None for p in P): return None
    d = P[0].copy(); d["pred"] = np.mean([p.pred.values for p in P], 0); return d


def series(w, t):
    X, T = xgb3(w, t), load(w, "tf", t)
    day = lambda s: s.groupby(s.index.normalize()).mean()
    y = day(X.y); out = dict(dates=[d.strftime("%Y-%m-%d") for d in y.index], actual=[r2(v) for v in y],
                             xgb=[r2(v) for v in day(X.pred)], tf=[r2(v) for v in day(T.pred)])
    hr = lambda d: (d.pred - d.y).abs().groupby(d.index.hour).mean()
    out["hour_mae"] = dict(xgb=[r2(v) for v in hr(X)], tf=[r2(v) for v in hr(T)])
    if t == "S":
        out["hour_abs_actual"] = [r2(v) for v in X.y.abs().groupby(X.index.hour).mean()]
        out["hour_mean_actual"] = [r2(v) for v in X.y.groupby(X.index.hour).mean()]
    return out


R2 = pd.read_csv(RES / "round2.csv")
board = [{k: (r2(v) if isinstance(v, float) else (None if pd.isna(v) else v)) for k, v in r.items()}
         for r in R2[["window", "target", "model", "n", "MAE", "RMSE", "ref", "vs_ref_pct", "dm_p", "vs_xgb_pct", "dm_p_xgb", "sign_acc", "bal_acc"]].to_dict("records")]
for b, r in zip(board, R2.to_dict("records")):   # keep p-values unrounded
    b["dm_p"] = None if pd.isna(r["dm_p"]) else float(f"{r['dm_p']:.2g}")
    b["dm_p_xgb"] = None if pd.isna(r["dm_p_xgb"]) else float(f"{r['dm_p_xgb']:.2g}")

xgb_mean = {f"{w}_{t}": r2((xgb3(w, t).pred - xgb3(w, t).y).abs().mean()) for w in WINDOWS for t in TARGETS}   # MAE of the 3-seed mean forecast

A = pd.read_csv(RES / "stage2_a_errors.csv")
s2a = [dict(window=r.window, model=r.model, corr=r2(r.corr), sd_eDA=r2(r.sd_eDA), sd_eRT=r2(r.sd_eRT), sd_imp=r2(r.sd_eImp),
            cov_share=r2(r.var_share_cov), hour=[r2(getattr(r, f"corr_h{h:02d}")) for h in range(24)]) for r in A.itertuples()]
B = pd.read_csv(RES / "stage2_b.csv"); s2b = [{k: (r2(v) if isinstance(v, float) else v) for k, v in r.items()} for r in B.to_dict("records")]
for b, r in zip(s2b, B.to_dict("records")):
    b["dm_p"] = float(f"{r['dm_p']:.2g}"); b["spread_dm_p"] = None if pd.isna(r["spread_dm_p"]) else float(f"{r['spread_dm_p']:.2g}")
C = pd.read_csv(RES / "stage2_c_spread.csv"); s2c = [{k: (r2(v) if isinstance(v, float) else v) for k, v in r.items()} for r in C.to_dict("records")]
for c, r in zip(s2c, C.to_dict("records")): c["p"] = float(f"{r['p']:.2g}")
D = pd.read_csv(RES / "stage2_d_conditions.csv"); s2d = [{k: (r2(v) if isinstance(v, float) else v) for k, v in r.items()} for r in D.to_dict("records")]

abl = []
S = pd.read_csv(RES / "ablation_reserve_seeds.csv")
for r in S.itertuples(): abl.append(dict(model="XGB（3 种子）", window=r.window, target=r.target, full=r2(r.full_mean), nores=r2(r.nores_mean), change=round(float(r.change_mean), 3), p=float(f"{r.p:.2g}")))
T = pd.read_csv(RES / "ablation_reserve_tf.csv")
for r in T[T.kind == "ablation"].itertuples(): abl.append(dict(model="Transformer", window=r.window, target=r.target, full=r2(r.mae_ref), nores=r2(r.mae_alt), change=round(float(r.change_pct), 3), p=float(f"{r.p:.2g}")))

data = dict(built=pd.Timestamp.now().strftime("%Y-%m-%d"), board=board, xgb_mean=xgb_mean,
            series={f"{w}_{t}": series(w, t) for w in WINDOWS for t in TARGETS},
            s2a=s2a, s2b=s2b, s2c=s2c, s2d=s2d, ablation=abl)
DOCS.mkdir(exist_ok=True)
(DOCS / "data.json").write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print("docs/data.json", round((DOCS / "data.json").stat().st_size / 1024), "KB")
