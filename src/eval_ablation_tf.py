"""TF reserve ablation (amendment 3, TF part): GPU full (tf_gfull) vs GPU no-reserve (tf_gnores), same tuned hyperparameters,
3-seed average per refit. Also GPU full vs the round-2 CPU TF as a device/run-noise reference.
Writes results/ablation_reserve_tf.md and .csv."""
import sys; sys.path.insert(0, str(__import__("pathlib").Path(__file__).parent))
import pandas as pd
from evaluate import dm, load, RES

rows = []
for w in ("main", "second"):
    for t in ("DA", "RT", "S"):
        for ref, alt, kind in (("tf_gfull", "tf_gnores", "ablation"), ("tf", "tf_gfull", "device")):
            a, b = load(w, ref, t), load(w, alt, t)
            if a is None or b is None: continue
            ea = (a.pred - a.y).abs(); eb = (b.pred - b.y).abs()
            z, p = dm(eb.groupby(eb.index.normalize()).mean().values, ea.groupby(ea.index.normalize()).mean().values)
            rows.append(dict(kind=kind, window=w, target=t, ref=ref, alt=alt, mae_ref=ea.mean(), mae_alt=eb.mean(),
                             change_pct=100 * (eb.mean() / ea.mean() - 1), dm_z=z, p=p))
D = pd.DataFrame(rows); D.to_csv(RES / "ablation_reserve_tf.csv", index=False)
md = ["# TF reserve-forecast ablation (amendment 3, exploratory)", "",
      "ablation: no-reserve TF vs full TF, both on GPU with the round-2 tuned hyperparameters (+ = removing reserves hurts).",
      "device: GPU full TF vs round-2 CPU TF (reference for run-to-run noise). DM: HAC lag 7 on daily-mean absolute errors.", "",
      "| kind | window | target | MAE ref | MAE alt | change % | DM z | p |", "|---|---|---|---|---|---|---|---|"]
md += [f"| {r.kind} | {r.window} | {r.target} | {r.mae_ref:.2f} | {r.mae_alt:.2f} | {r.change_pct:+.1f} | {r.dm_z:.2f} | {r.p:.3f} |" for r in D.itertuples()]
open(RES / "ablation_reserve_tf.md", "w", encoding="utf-8").write("\n".join(md) + "\n"); print("\n".join(md))
