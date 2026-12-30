"""Stage 2 (plan amendment 1): relation between the DA and RT forecasts, from stage-1 out-of-sample forecasts only.

(a) dependence of the DA and RT forecast errors: correlation overall, by hour and by month; variance decomposition
    of the implied-spread error; whether the errors move with the same gate-feasible drivers.
(c) implied spread (DA forecast - RT forecast) versus the direct spread model; sign disagreement and who is right.
(d) conditions under which DA and RT diverge most (actual spread S = DA - RT), by terciles of gate-feasible inputs,
    hour block, month and day type.
Models: XGB (3-seed mean forecast) and the day-token Transformer (3-seed mean inside run_nn).
Writes results/stage2.md and results/stage2_*.csv.
"""
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import numpy as np, pandas as pd
from evaluate import load, RES, dm

ROOT = pathlib.Path(__file__).resolve().parents[1]
P = pd.read_csv(ROOT / "data/work/panel.csv.gz", index_col="ts", parse_dates=True)
MODELS = {"xgb3": ["xgb", "xgb_s1", "xgb_s2"], "tf": ["tf"]}
DRIVERS = {"load forecast": "bf_load_forecast_mw", "net load forecast": "bf_net_load_forecast_mw",
           "PV forecast": "bf_pv_forecast_mw", "wind forecast": "bf_wind_forecast_mw",
           "hydro forecast": "bf_hydro_forecast_mw", "reserve up forecast": "bf_reserve_up_forecast_mw",
           "maintenance capacity": "bf_maint_cap_total_mw", "DA nodal price D-1": "px_danodal_d1",
           "spread D-7..D-13 mean": "px_S_d7to13_mean"}


def fc(w, names, t):
    xs = [load(w, n, t) for n in names]
    xs = [x for x in xs if x is not None]
    if not xs: return None
    return pd.DataFrame({"y": xs[0]["y"], "pred": sum(x["pred"] for x in xs) / len(xs)})


def hour_block(h):
    return pd.cut(h, [-1, 5, 9, 13, 17, 21, 23], labels=["00-06", "06-10", "10-14", "14-18", "18-22", "22-24"])


md = ["# Stage 2: relation between day-ahead and real-time forecasts", "",
      "Out-of-sample forecasts only. S = DA - RT. XGB = mean of seeds 0-2; TF = day-token Transformer (3 seeds).", ""]
A, C, D = [], [], []
for w in ("main", "second"):
    for mname, names in MODELS.items():
        da, rt, s = fc(w, names, "DA"), fc(w, names, "RT"), fc(w, names, "S")
        if da is None or rt is None: continue
        eDA = da.pred - da.y; eRT = rt.pred - rt.y; eImp = eDA - eRT        # implied-spread error
        idx = eDA.index
        r = dict(window=w, model=mname, corr=eDA.corr(eRT), sd_eDA=eDA.std(), sd_eRT=eRT.std(), sd_eImp=eImp.std(),
                 var_share_cov=2 * np.cov(eDA, eRT)[0, 1] / (eDA.var() + eRT.var()))
        # by hour / month
        for h, g in pd.DataFrame({"a": eDA, "b": eRT}).groupby(idx.hour): r[f"corr_h{h:02d}"] = g.a.corr(g.b)
        for m, g in pd.DataFrame({"a": eDA, "b": eRT}).groupby(idx.strftime("%Y-%m")): r[f"corr_{m}"] = g.a.corr(g.b)
        # shared drivers: Spearman corr of each error with drivers
        for k, c in DRIVERS.items():
            r[f"rho_eDA_{k}"] = eDA.corr(P.loc[idx, c], method="spearman")
            r[f"rho_eRT_{k}"] = eRT.corr(P.loc[idx, c], method="spearman")
        A.append(r)
        # (c) implied vs direct
        if s is not None:
            imp = da.pred - rt.pred; y = s.y
            ei, ed = (imp - y).abs(), (s.pred - y).abs()
            z, p = dm(ei.groupby(ei.index.normalize()).mean().values, ed.groupby(ed.index.normalize()).mean().values)
            nz = y != 0; dis = (np.sign(imp) != np.sign(s.pred)) & nz
            C.append(dict(window=w, model=mname, mae_implied=ei.mean(), mae_direct=ed.mean(), dm_z=z, p=p,
                          sd_implied=imp.std(), sd_direct=s.pred.std(), sd_actual=y.std(),
                          sign_acc_implied=(np.sign(imp[nz]) == np.sign(y[nz])).mean(),
                          sign_acc_direct=(np.sign(s.pred[nz]) == np.sign(y[nz])).mean(),
                          disagree_share=dis.sum() / nz.sum(),
                          implied_right_when_disagree=(np.sign(imp[dis]) == np.sign(y[dis])).mean(),
                          mean_abs_S_when_disagree=y[dis].abs().mean(), mean_abs_S_when_agree=y[nz & ~dis].abs().mean()))
    # (d) divergence conditions, actual spread on the test window (model-free)
    t0, t1 = fc(w, ["xgb"], "S").index[[0, -1]]
    Q = P.loc[t0:t1].copy(); Q["absS"] = Q.S.abs()
    for k, c in DRIVERS.items():
        q = pd.qcut(Q[c].rank(method="first"), 3, labels=["low", "mid", "high"])
        for lev, g in Q.groupby(q, observed=True):
            D.append(dict(window=w, factor=k, level=str(lev), mean_S=g.S.mean(), mean_absS=g.absS.mean(), share_DA_above=(g.S > 0).mean(), n=len(g)))
    for k, key in {"hour block": hour_block(Q.index.hour), "month": Q.index.strftime("%Y-%m"),
                   "workday": np.where(Q.cal_is_workday == 1, "workday", "non-workday")}.items():
        for lev, g in Q.groupby(np.asarray(key)):
            D.append(dict(window=w, factor=k, level=str(lev), mean_S=g.S.mean(), mean_absS=g.absS.mean(), share_DA_above=(g.S > 0).mean(), n=len(g)))

A, C, D = pd.DataFrame(A), pd.DataFrame(C), pd.DataFrame(D)
A.to_csv(RES / "stage2_a_errors.csv", index=False); C.to_csv(RES / "stage2_c_spread.csv", index=False); D.to_csv(RES / "stage2_d_conditions.csv", index=False)

md += ["## (a) DA and RT forecast errors", "",
       "| window | model | corr(eDA, eRT) | sd eDA | sd eRT | sd implied-spread error | covariance offset share |", "|---|---|---|---|---|---|---|"]
for r in A.itertuples():
    md.append(f"| {r.window} | {r.model} | {r.corr:.2f} | {r.sd_eDA:.1f} | {r.sd_eRT:.1f} | {r.sd_eImp:.1f} | {r.var_share_cov:.2f} |")
md += ["", "Covariance offset share = 2 cov / (var eDA + var eRT): the part of the two error variances cancelled in the difference.", "",
       "Correlation by hour (XGB):", ""]
hc = [c for c in A.columns if c.startswith("corr_h")]
md += ["| window | " + " | ".join(c[-2:] for c in hc) + " |", "|---|" + "---|" * len(hc)]
for r in A[A.model == "xgb3"].itertuples():
    md.append(f"| {r.window} | " + " | ".join(f"{getattr(r, c):.2f}" for c in hc) + " |")
md += ["", "Spearman correlation of each error with gate-feasible drivers (XGB):", "", "| window | driver | rho eDA | rho eRT |", "|---|---|---|---|"]
for r in A[A.model == "xgb3"].to_dict("records"):
    for k in DRIVERS: md.append(f"| {r['window']} | {k} | {r[f'rho_eDA_{k}']:.2f} | {r[f'rho_eRT_{k}']:.2f} |")
md += ["", "## (c) Implied spread versus direct spread model", "",
       "| window | model | MAE implied | MAE direct | DM p | sd implied | sd direct | sd actual | sign acc implied | sign acc direct | disagree share | implied right when disagree | mean abs S disagree / agree |",
       "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
for r in C.itertuples():
    md.append(f"| {r.window} | {r.model} | {r.mae_implied:.2f} | {r.mae_direct:.2f} | {r.p:.3f} | {r.sd_implied:.1f} | {r.sd_direct:.1f} | {r.sd_actual:.1f} | "
              f"{r.sign_acc_implied:.3f} | {r.sign_acc_direct:.3f} | {r.disagree_share:.2f} | {r.implied_right_when_disagree:.2f} | {r.mean_abs_S_when_disagree:.0f} / {r.mean_abs_S_when_agree:.0f} |")
md += ["", "## (d) When do DA and RT diverge? (actual spread, test windows)", "",
       "| window | factor | level | mean S | mean abs S | share DA > RT | n |", "|---|---|---|---|---|---|---|"]
for r in D.itertuples():
    md.append(f"| {r.window} | {r.factor} | {r.level} | {r.mean_S:.1f} | {r.mean_absS:.1f} | {r.share_DA_above:.2f} | {r.n} |")
open(RES / "stage2.md", "w", encoding="utf-8").write("\n".join(md) + "\n")
print("\n".join(md[:60]))
