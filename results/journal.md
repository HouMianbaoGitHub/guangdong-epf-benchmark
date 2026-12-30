# Journal

## 2026-12-30 Project set up
- GD-Spot v1.1 downloaded (MD5 19de70ea537d6cc454a59da31a3e5eb5), PLAN.md written before any model was fitted.

## 2026-12-30 Round 1 complete
- naive / LEAR / XGB for DA, RT, S in both windows; results/round1.md. LEAR on S hit a LARS degeneracy; fallback added (drop constant columns, jitter, LassoCV); the fallback was never triggered in the final runs.
- Round 2 (neural, Optuna on validation) launched on bigmem after amendment 2.

## 2026-12-30 — Plan amendment 3: reserve ablation (pre-registered, not run yet)
Drop bf_reserve_up/down_forecast_mw from LEAR, XGB and the tuned Transformer; DA/RT/S, both windows;
DM test; rule = MAE +1 % and p<0.05 in both windows. Exploratory. Runs after round 2 finishes.

## 2026-12-30 — Reserve ablation, LEAR and XGB (amendment 3; results/ablation_reserve.md)
Dropped bf_reserve_up/down_forecast_mw (64 features). Rule (+1 % and p<0.05 in both windows) is met for no model/target.
- XGB RT: +2.9 % (p 0.004) main, +3.2 % (p 0.096) second -> consistent direction, second window not significant.
- XGB S: +4.3 % (p 0.011) main but -2.0 % (p 0.005) second -> contradictory.
- XGB DA: +1.3 % (p 0.29), +2.2 % (p 0.09).
- LEAR: unstable (main DA -9.5 %, p 0.035, i.e. better without reserves; second RT +7.7 %, p 0.06); LASSO selection reacts strongly to any feature change.
Caveat: XGB re-selects among 20 random configs per refit, so part of these differences is selection noise; no seed-replicate yet.
Transformer ablation pending (after round 2).

## 2026-12-30 — Seed replication of the XGB reserve ablation (pre-registered before running)
XGB full and _nores refitted with seeds 1 and 2 (seed 0 = runs above; seed changes the 20 random configs and the trees).
Report: (i) seed-to-seed spread of MAE for the full model; (ii) full vs no-reserve with the 3-seed mean forecast,
same rule (+1 % and DM p<0.05 in both windows); (iii) per-seed sign of the change. LEAR is deterministic, not repeated.

## 2026-12-30 — Seed replication result (results/ablation_reserve_seeds.md)
Seed-to-seed MAE spread of the full XGB is 1-3 % (e.g. main DA 65.1-67.1), as large as the seed-0 ablation effects.
3-seed mean: main DA -0.8 % (p 0.10), RT +0.7 % (p 0.06), S +1.7 % (p 0.012); second DA -0.3 %, RT +0.5 %, S -0.4 % (all p>0.1).
Per-seed signs flip for every target. The seed-0 "+3 % on RT" was selection noise. Rule not met anywhere:
no measurable contribution of the day-ahead reserve forecasts to DA, RT or spread accuracy.
Side lesson: single-seed XGB differences below ~3 % are not interpretable here; use 3-seed means for later comparisons.
