"""Stage 2(b): two-step RT (XGB + DA input) vs separate RT, 3-seed means. Writes results/stage2_b.md/.csv."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
import numpy as np, pandas as pd
from evaluate import dm, load, RES

def m3(w, base, t):
    xs = [load(w, base + s, t) for s in ("", "_s1", "_s2")]
    return pd.DataFrame({"y": xs[0].y, "pred": sum(x.pred for x in xs) / 3}), [float((x.pred - x.y).abs().mean()) for x in xs]

def dly(e): return e.groupby(e.index.normalize()).mean().values
rows = []
for w in ("main", "second"):
    base, bs = m3(w, "xgb", "RT"); eb = (base.pred - base.y).abs()
    Sd, _ = m3(w, "xgb", "S"); eS = (Sd.pred - Sd.y).abs()
    for v, lab in (("xgb2fc", "DA forecast as input (gate-feasible)"), ("xgb2act", "realised DA as input (after DA clearing)")):
        x, xs = m3(w, v, "RT"); ex = (x.pred - x.y).abs(); z, p = dm(dly(ex), dly(eb))
        r = dict(window=w, variant=lab, mae_sep=eb.mean(), mae_2step=ex.mean(), change_pct=100 * (ex.mean() / eb.mean() - 1), dm_p=p,
                 seeds_sep=bs, seeds_2step=xs)
        if v == "xgb2act":  # spread known-DA minus predicted RT vs direct spread model
            z2, p2 = dm(dly(ex), dly(eS)); r.update(spread_mae_direct=eS.mean(), spread_mae_knownDA=ex.mean(), spread_dm_p=p2)
        rows.append(r)
D = pd.DataFrame(rows); D.to_csv(RES / "stage2_b.csv", index=False)
md = ["# Stage 2(b): two-step RT model (XGB, 3-seed mean)", "", "| window | variant | RT MAE separate | RT MAE two-step | change % | DM p | seeds separate | seeds two-step |", "|---|---|---|---|---|---|---|---|"]
for r in rows:
    md.append(f"| {r['window']} | {r['variant']} | {r['mae_sep']:.2f} | {r['mae_2step']:.2f} | {r['change_pct']:+.1f} | {r['dm_p']:.3f} | "
              + " / ".join(f"{v:.1f}" for v in r['seeds_sep']) + " | " + " / ".join(f"{v:.1f}" for v in r['seeds_2step']) + " |")
md += ["", "Spread once DA is known (realised DA minus two-step RT forecast) vs the direct gate-time spread model:", "",
       "| window | spread MAE direct (gate) | spread MAE with known DA | DM p |", "|---|---|---|---|"]
for r in rows:
    if "spread_mae_direct" in r and not pd.isna(r.get("spread_mae_direct")):
        md.append(f"| {r['window']} | {r['spread_mae_direct']:.2f} | {r['spread_mae_knownDA']:.2f} | {r['spread_dm_p']:.3f} |")
open(RES / "stage2_b.md", "w", encoding="utf-8").write("\n".join(md) + "\n"); print("\n".join(md))
