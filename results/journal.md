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

## 2026-12-30 — Round 2 (neural) results without PatchCI (results/round2.md)
tf, lstm, mlp done for both windows (Optuna 30 trials on first-refit validation, 3 seeds). PatchCI: only second DA done
(51.96, 6 h per target on CPU); remaining 5 targets to move to the GPU after E118.
- DA: XGB best in both windows (65.09 / 44.18); TF second (68.83, +5.7 % p 0.19 / 44.28, +0.2 % p 0.97).
- RT: XGB best (108.25 / 59.74); TF +4.3 % (p 0.002) / +1.8 % (p 0.48).
- S: all direct models within ~3 % of zero; best main TF 83.49 (-1.4 % vs zero, p 0.25), second XGB 50.84 (-3.1 %, p 0.08).
  Spread from separate DA/RT forecasts (_diff) is worse than zero in every case. Balanced accuracy 0.51-0.58.
- XGB above is seed 0; its 3-seed mean (65.63, 108.99, 84.37 / 44.34, 58.85, 50.15) does not change the ranking.
Confirmatory reading (amendment 2): neural models do not beat the tuned tree baseline on this data.

## 2026-12-30 — Stage 2 (a)(c)(d) results and (b) specification (results/stage2.md)
(a) DA and RT errors are strongly correlated: 0.62 (main), 0.41 (second), highest at night (~0.8 main), lowest
    12-13 h and evenings; the difference cancels about half (main) / a third (second) of the two error variances,
    yet the implied spread is still worse than the direct spread model.
(c) Direct spread beats implied spread for XGB (3-seed) and TF in both windows (DM p<0.001). Implied spread has
    larger forecast variance (sd 28-44 vs 15-20; actual sd 93-143). When the two disagree in sign (18-27 % of hours)
    the implied sign is right only 46-51 % of the time.
(d) Actual spread: DA > RT in ~60 % of hours, but large negative spreads (RT spikes) dominate |S|. Main window:
    high load / net-load forecast terciles have mean S -36 and mean |S| 139 vs 51 in the low tercile; 2026-04 mean S -92,
    |S| 171; evening 18-22 h largest |S|; non-workdays more negative. Second window effects are weaker.
(b) Specified before running (run_twostep.py): XGB RT + DA input. 'fc' = gate-feasible out-of-fold DA forecast
    (5 contiguous folds with the round-1 DA configuration of each refit; test = round-1 DA forecast of the same seed);
    'act' = realised DA price (post-DA-clearing information set, not gate-feasible; exploratory). Seeds 0-2;
    compare 3-seed means with the separate XGB RT (3-seed) by DM test. The DA-forecast uncertainty input named in
    amendment 1 is not included (no out-of-fold uncertainty measure available); reported as a deviation.

## 2026-12-30 — Stage 2(b) results (results/stage2_b.md)
- Gate-feasible two-step (OOF DA forecast as input): RT MAE 108.60 vs 108.99 separate (-0.4 %, p 0.82) main;
  59.52 vs 58.85 (+1.1 %, p 0.34) second. No gain: the DA forecast adds nothing the features do not already carry.
- Realised DA as input (post-DA-clearing information, exploratory): RT MAE -10.9 % (97.16) main, -16.7 % (49.02) second, p<0.001.
- But the spread with DA known (realised DA minus that RT forecast) is not better than the gate-time direct spread model
  (97.16 vs 84.37, p 0.10 main; 49.02 vs 50.15, p 0.33 second) nor than predicting zero (84.67 / 52.44).
  Knowing DA helps forecast the RT level, not the RT-DA deviation: the deviation remains unpredictable.

## 2026-12-31 第二轮 PatchCI 完成（bigmem CPU）
- 6 项全部完成，已并入 results/round2.md。MAE（main / second）：DA 74.39 / 51.96（对 XGB +14.3% / +17.6%），RT 120.29 / 69.73（+11.1% / +16.7%），S 84.04 / 54.45（对 zero −0.7% p 0.56 / +3.8% p 0.03）。与 JEPX E118 一致：patch + 通道独立结构不如 XGB 和日 token 的 TF。

## 2026-12-31 预登记：Transformer 备用消融（Amendment 3 的 TF 部分；写于运行前）
- 已知：TF 第二轮结果、XGB/LEAR 的消融结果（XGB 无可测的备用贡献）。TF 消融结果此前未见。
- 做法：沿用第二轮 TF 每个窗口 × 目标调好的超参（--hp-from tf，不重新搜索），同一设备（GPU PC，RTX 6000 Ada）跑两组：
  full（--tag _gfull，全部特征）与 nores（--tag _gnores，--drop bf_reserve_up_forecast_mw bf_reserve_down_forecast_mw）；每次重训取种子 0/1/2 平均。
  两组都在 GPU 上重跑，对比 full_gpu 与 nores_gpu，避免 CPU/GPU 数值差异混进来；另报 GPU full 与第二轮 CPU TF 的差异，作为设备 / 运行噪声的参照。
- 判断（同 Amendment 3）：nores 比 full MAE 高 ≥1% 且 DM p<0.05，并且两个窗口都成立，才算备用有贡献。探索性。

## 2026-12-31 Transformer 备用消融结果（GPU，按预登记判断）
- 12 个任务，每个约 1–3 分钟（GPU）。结果 results/ablation_reserve_tf.{md,csv}，脚本 src/eval_ablation_tf.py。
- 去掉备用后 MAE 变化（main / second）：DA +3.2%（p 0.052）/ −5.2%（p 0.15）；RT −0.3% / −1.7%；S +0.3% / +0.4%，都不显著。
- 设备 / 运行噪声参照（GPU full 对第二轮 CPU TF）：−1.9% 到 +0.7%，都不显著，与消融效应量级相当。
- 判断：任何目标都不满足"两个窗口都 +1% 且 p<0.05"。TF 也没有可测的备用贡献，与 XGB、LEAR 结论一致。Amendment 3 的三个模型全部完成。
