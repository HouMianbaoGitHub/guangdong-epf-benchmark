"""Reserve ablation (plan amendment 3): full vs _nores models, MAE change and DM test on daily-mean absolute errors.
Writes results/ablation_reserve.md and .csv."""
import sys; sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
import numpy as np, pandas as pd
from evaluate import dm, load, RES

TAG = sys.argv[1] if len(sys.argv) > 1 else "_nores"
rows = []
for w in ("main", "second"):
    for m in ("lear", "xgb"):
        for t in ("DA", "RT", "S"):
            a, b = load(w, m, t), load(w, m + TAG, t)
            if a is None or b is None: continue
            ea = (a.pred - a.y).abs(); eb = (b.pred - b.y).abs()
            da = ea.groupby(ea.index.normalize()).mean(); db = eb.groupby(eb.index.normalize()).mean()
            z, p = dm(db.values, da.values)  # >0: ablated worse
            r = dict(window=w, model=m, target=t, mae_full=ea.mean(), mae_nores=eb.mean(),
                     change_pct=100 * (eb.mean() / ea.mean() - 1), dm_z=z, p=p)
            if t == "S":
                r["sign_full"] = (np.sign(a.pred) == np.sign(a.y)).mean(); r["sign_nores"] = (np.sign(b.pred) == np.sign(b.y)).mean()
            rows.append(r)
D = pd.DataFrame(rows); D.to_csv(RES / "ablation_reserve.csv", index=False)
md = ["# Reserve-forecast ablation (plan amendment 3, exploratory)", "",
      "Change = MAE without the two reserve forecasts relative to the full model (+ = removing reserves hurts).",
      "DM: HAC lag 7 on daily-mean absolute errors. Rule: reserves matter if +1 % and p<0.05 in both windows.", "",
      "| window | model | target | MAE full | MAE no reserves | change % | DM z | p |", "|---|---|---|---|---|---|---|---|"]
for r in rows:
    md.append(f"| {r['window']} | {r['model']} | {r['target']} | {r['mae_full']:.2f} | {r['mae_nores']:.2f} | {r['change_pct']:+.1f} | {r['dm_z']:.2f} | {r['p']:.3f} |")
open(RES / "ablation_reserve.md", "w", encoding="utf-8").write("\n".join(md) + "\n")
print("\n".join(md))
