"""Seed replication of the XGB reserve ablation: seeds 0 (untagged), 1, 2.
Writes results/ablation_reserve_seeds.md and .csv."""
import sys; sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
import numpy as np, pandas as pd
from evaluate import dm, load, RES

def get(w, base, t, s):
    return load(w, base if s == 0 else f"{base}_s{s}", t)

rows = []; md = ["# XGB reserve ablation, seed replication (exploratory)", "",
    "Seeds 0, 1, 2 change the 20 random configurations and the trees. 'mean' = 3-seed mean forecast.",
    "Change = no-reserve vs full (+ = removing reserves hurts). DM HAC lag 7 on daily-mean absolute errors.", "",
    "| window | target | full MAE s0 / s1 / s2 | no-res MAE s0 / s1 / s2 | change % s0 / s1 / s2 | full mean | no-res mean | change % (mean) | DM z | p |",
    "|---|---|---|---|---|---|---|---|---|---|"]
for w in ("main", "second"):
    for t in ("DA", "RT", "S"):
        F = [get(w, "xgb", t, s) for s in (0, 1, 2)]; N = [get(w, "xgb_nores", t, s) for s in (0, 1, 2)]
        if any(x is None for x in F + N): print("missing", w, t); continue
        y = F[0].y
        mf = [float((f.pred - y).abs().mean()) for f in F]; mn = [float((n.pred - y).abs().mean()) for n in N]
        pf = sum(f.pred for f in F) / 3; pn = sum(n.pred for n in N) / 3
        ef = (pf - y).abs(); en = (pn - y).abs()
        z, p = dm(en.groupby(en.index.normalize()).mean().values, ef.groupby(ef.index.normalize()).mean().values)
        ch = [100 * (b / a - 1) for a, b in zip(mf, mn)]; cm = 100 * (en.mean() / ef.mean() - 1)
        rows.append(dict(window=w, target=t, full=mf, nores=mn, change=ch, full_mean=ef.mean(), nores_mean=en.mean(), change_mean=cm, dm_z=z, p=p))
        f3 = lambda v: " / ".join(f"{x:.2f}" for x in v); c3 = lambda v: " / ".join(f"{x:+.1f}" for x in v)
        md.append(f"| {w} | {t} | {f3(mf)} | {f3(mn)} | {c3(ch)} | {ef.mean():.2f} | {en.mean():.2f} | {cm:+.1f} | {z:.2f} | {p:.3f} |")
pd.DataFrame(rows).to_csv(RES / "ablation_reserve_seeds.csv", index=False)
open(RES / "ablation_reserve_seeds.md", "w", encoding="utf-8").write("\n".join(md) + "\n"); print("\n".join(md))
