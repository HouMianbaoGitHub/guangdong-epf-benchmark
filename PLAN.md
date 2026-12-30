# Research plan (pre-registered, 2026-12-30, before any model was fitted)

## Question

In the Guangdong spot market a demand-side participant settles its declared day-ahead
consumption at the day-ahead uniform settlement-point price (DA) and the deviation of
its actual consumption at the real-time price (RT). The spread s = DA − RT therefore
decides whether shifting quantity between the two settlements pays. We ask:

1. **Predictability.** How much of the hourly spread can be forecast at the D−1 12:30
   gate, compared with each price on its own? Is a model trained on the spread better
   than the difference of two price forecasts?
2. **Drivers.** Which inputs carry the information: day-ahead load and renewable
   forecasts, reserves and maintenance, congestion, West-to-East imports, weather,
   typhoon proximity, the calendar, and recent spreads?
3. **Sign and distribution.** How well can the direction and the quantiles of the spread
   be forecast? The dataset authors report a LEAR sign accuracy of 0.597
   (balanced 0.572) for January–April 2026; we use this as a reference.
4. **Value.** What would a simple, bounded rule that shifts declared day-ahead quantity
   in the direction of the forecast spread have earned per MWh of consumption, before
   deviation penalties and transaction costs that the data do not contain?

## Data

GD-Spot v1.1 (Liu et al., 2026, Zenodo, https://doi.org/10.5281/zenodo.23856339,
CC BY 4.0), downloaded by `src/fetch_data.py` (MD5 checked). Targets:
`day_ahead_price` and `real_time_price` in `data/market/legacy_settlement.csv` (CNY/MWh,
Beijing time, hourly). Inputs only as available at the gate, following the dataset's
availability labels: day-ahead boundary forecasts, the d2 ICON weather vintage, calendar,
and lagged prices and actuals no newer than the dataset's rules allow. Typhoon best tracks
are retrospective and enter only a sensitivity run, labelled as such.

## Evaluation design (fixed in advance)

- Test windows as in the GD-Spot protocol: main 2025-12-01 to 2026-04-30 (151 days) and
  second 2025-07-01 to 2025-10-31 (123 days). Rolling prediction; refits every 30 days;
  labels used for fitting and validation end no later than D−7 (dataset convention).
- Hyper-parameters chosen only on the validation days before each refit, with the same
  search budget for every model family (lesson from our JEPX study, where unequal tuning
  inflated the gap to LEAR).
- Models: naive (zero spread; same hour one week earlier), LEAR (asinh, LASSO, daily
  recalibration, window sets chosen on validation), gradient-boosted trees (point and
  quantile), and a day-token Transformer. Each is run three ways where it applies:
  DA and RT separately (spread = difference), and the spread directly.
- Metrics: MAE and RMSE of DA, RT and spread; sign accuracy and balanced accuracy;
  pinball loss and interval coverage; Diebold–Mariano tests with HAC variance
  (lag 7 days) on daily mean losses. Results by month and by hour.
- Value rule: shift a fixed share k ∈ {5%, 10%, 20%} of hourly consumption from the
  real-time to the day-ahead settlement when the forecast spread is negative, and the
  reverse when positive; report revenue per MWh with block-bootstrap intervals. This is
  an illustration under stated assumptions, not trading advice.

## Decision rules

- A model is called better than another only if the pooled test MAE is lower and the DM
  test gives p < 0.05.
- Findings that depend on one window only are reported as such.
- Every run is logged in `results/journal.md` before it is evaluated; changes to this
  plan are appended with a date, never rewritten.

## Limits known in advance

The sample is short (16 months), spans market-rule changes, and the settlement series is
not reconciled against official records (dataset README, known limitations 1–7). Some
input series end on 28 June 2025. We do not model deviation penalties or contract
positions.

## Amendment 1 (2026-12-30; written after only one round-1 number had been seen: main-window LEAR DA MAE 75.3 CNY/MWh, and before any RT or spread result)

Order of work, following the project owner's direction: first forecast DA and RT separately,
then study how the two are related.

- Stage 1: separate DA and RT forecasts (round 1 baselines; later tuned models).
- Stage 2: the relation between them, using only stage-1 out-of-sample forecasts:
  (a) dependence of the two forecast errors (correlation by hour and month, and whether
      they share the same drivers);
  (b) a two-step RT model that also receives the DA forecast (and its uncertainty) as input,
      compared with the separate RT model;
  (c) the spread implied by the two forecasts versus a direct spread model, and when they
      disagree in sign;
  (d) conditions under which DA and RT diverge most (load and renewable forecast levels,
      reserves, maintenance, calendar, month), described with the same gate-feasible inputs.
  The decision rules above apply unchanged.

## Amendment 2 (2026-12-30; written after the round-1 baseline results were seen)

Round 1 (naive, LEAR, XGB) is complete; results in results/round1.md. Following the project owner's
request, round 2 adds neural models, with emphasis on Transformers, and tunes them the way our
JEPX study did, but on validation data only:

- Models: day-token Transformer, LSTM, MLP, and a patch / channel-independent Transformer
  (PatchCI, after Chen et al. 2026, 中国电力 59(5)); each for DA, RT and S (src/run_nn.py).
- Tuning: Optuna TPE, 30 trials per model, target and window, on the first refit of each window
  (train = labels <= R-7 except the last 28 days, validation = those 28 days); the chosen setting is
  kept for all refits of the window; 3 seeds averaged. XGB in round 1 already chose among 20
  configurations at every refit and LEAR among 8 window/criterion sets, so the baselines are not
  tuned less than the neural models.
- Because round-1 results were seen before this amendment, round 2 is confirmatory only for the
  neural models; any change to the baselines will be reported as exploratory.

## Amendment 3 (2026-12-30; reserve ablation, written after round-1 results and part of round 2 were seen, before any feature-importance or ablation result was computed)

Following the project owner's request, stage 2 adds an ablation of the day-ahead reserve forecasts
(`bf_reserve_up_forecast_mw`, `bf_reserve_down_forecast_mw`; full coverage 2025-01..2026-04, published before the gate).

- Runs: LEAR and XGB (round-1 protocol unchanged), and the round-2 day-token Transformer with the
  hyper-parameters already chosen for each target and window, each refitted without the two reserve columns.
  Targets DA, RT and S; both test windows; Transformer with the same 3 seeds.
- Comparison: MAE (and sign / balanced accuracy for S) of full minus ablated model, with the DM test
  (HAC, lag 7, daily-mean loss differentials) as in the main evaluation; also by hour block and month.
- Supporting description: XGB SHAP mean |value| for the two reserve columns relative to the other
  boundary forecasts, and the stage-2(d) divergence analysis split by reserve-forecast tercile.
- Decision rule: the reserves "matter" for a target only if removing them raises MAE by at least 1 %
  with DM p < 0.05 in both windows; otherwise reported as no measurable contribution.
- Status: exploratory (the decision to run it was taken after other results were seen).
