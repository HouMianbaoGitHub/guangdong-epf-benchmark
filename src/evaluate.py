"""Evaluate round-1 forecasts in out/ -> results/round1.md and results/round1.csv.

Spread forecasts come in two kinds: 'direct' (model trained on S) and 'diff' (DA forecast minus RT forecast
of the same model). Metrics: MAE, RMSE; for S also sign accuracy, balanced accuracy. Diebold-Mariano test on
daily mean absolute errors with Newey-West variance, lag 7 days, two-sided.
"""
import pathlib
import numpy as np, pandas as pd
from scipy.stats import norm

ROOT = pathlib.Path(__file__).resolve().parents[1]; OUT = ROOT / "out"; RES = ROOT / "results"; RES.mkdir(exist_ok=True)


import sys
MODELS = ("naive7", "lear", "xgb", "tf", "lstm", "mlp", "patchci")
NAME = sys.argv[1] if len(sys.argv) > 1 else "round1"


def dm(la, lb, lag=7):
    d = np.asarray(la) - np.asarray(lb); n = len(d); u = d - d.mean()
    v = u @ u / n + 2 * sum((1 - k / (lag + 1)) * (u[k:] @ u[:-k] / n) for k in range(1, lag + 1))
    z = d.mean() / np.sqrt(v / n); return z, 2 * norm.sf(abs(z))


def load(w, m, t):
    f = OUT / f"{w}_{m}_{t}.csv.gz"
    return pd.read_csv(f, index_col=0, parse_dates=True) if f.exists() else None


def forecasts(w):
    F = {}
    for t in ("DA", "RT", "S"):
        for m in MODELS:
            x = load(w, m, t)
            if x is not None: F[(t, m)] = x
    z = load(w, "zero", "S")
    if z is not None: F[("S", "zero")] = z
    for m in MODELS[1:]:
        if ("DA", m) in F and ("RT", m) in F:
            F[("S", m + "_diff")] = pd.DataFrame({"y": F[("DA", m)]["y"] - F[("RT", m)]["y"], "pred": F[("DA", m)]["pred"] - F[("RT", m)]["pred"]})
    return F


def main():
    rows = []
    for w in ("main", "second"):
        F = forecasts(w)
        for (t, m), x in F.items():
            e = x["pred"] - x["y"]; r = dict(window=w, target=t, model=m, n=int(e.notna().sum()), MAE=e.abs().mean(), RMSE=np.sqrt((e ** 2).mean()))
            if t == "S" and m != "zero":
                s, p = np.sign(x["y"]), np.sign(x["pred"]); ok = s != 0
                r["sign_acc"] = float((s[ok] == p[ok]).mean())
                r["bal_acc"] = float(np.mean([(p[ok & (s == c)] == c).mean() for c in (-1, 1)]))
            ref = ("S", "zero") if t == "S" else (t, "naive7")
            if (t, m) != ref and ref in F:
                la = (x["pred"] - x["y"]).abs().groupby(x.index.normalize()).mean()
                lb = (F[ref]["pred"] - F[ref]["y"]).abs().groupby(F[ref].index.normalize()).mean()
                z, pv = dm(la, lb.reindex(la.index)); r.update(ref=ref[1], vs_ref_pct=100 * (la.mean() / lb.mean() - 1), dm_p=pv)
            xr = (t, "xgb")
            if m not in ("xgb", "naive7", "zero") and xr in F:
                la = (x["pred"] - x["y"]).abs().groupby(x.index.normalize()).mean()
                lb = (F[xr]["pred"] - F[xr]["y"]).abs().groupby(F[xr].index.normalize()).mean().reindex(la.index)
                z, pv = dm(la, lb); r.update(vs_xgb_pct=100 * (la.mean() / lb.mean() - 1), dm_p_xgb=pv)
            rows.append(r)
    R = pd.DataFrame(rows).sort_values(["window", "target", "MAE"])
    R.to_csv(RES / f"{NAME}.csv", index=False)
    fmt = R.round({"MAE": 2, "RMSE": 2, "sign_acc": 3, "bal_acc": 3, "vs_ref_pct": 1, "vs_xgb_pct": 1}).assign(dm_p=R["dm_p"].map(lambda v: "" if pd.isna(v) else f"{v:.1e}"), dm_p_xgb=R.get("dm_p_xgb", pd.Series(index=R.index, dtype=float)).map(lambda v: "" if pd.isna(v) else f"{v:.3f}"))
    open(RES / f"{NAME}.md", "w", encoding="utf-8").write(f"# {NAME} (CNY/MWh)\n\n" + fmt.to_markdown(index=False) + "\n")
    print(fmt.to_string(index=False))


if __name__ == "__main__":
    main()
