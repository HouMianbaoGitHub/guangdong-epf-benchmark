# Journal

## 2026-12-30 Project set up
- GD-Spot v1.1 downloaded (MD5 19de70ea537d6cc454a59da31a3e5eb5), PLAN.md written before any model was fitted.

## 2026-12-30 Round 1 complete
- naive / LEAR / XGB for DA, RT, S in both windows; results/round1.md. LEAR on S hit a LARS degeneracy; fallback added (drop constant columns, jitter, LassoCV); the fallback was never triggered in the final runs.
- Round 2 (neural, Optuna on validation) launched on bigmem after amendment 2.
